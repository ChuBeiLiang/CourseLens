"""STEP 10：读取公开HTML，不执行脚本、不携带Cookie；DNS校验后固定连接IP。

候选ID由工具层解析成URL；此层仍独立检查每次重定向，避免公共链接跳到本机服务。
"""
import hashlib
import http.client
import ipaddress
import socket
import ssl
import time
import re
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, quote
from datetime import datetime, timezone


class SourceReadError(Exception):
    def __init__(self, code, retryable=False):
        super().__init__(code)
        self.code=code;self.retryable=retryable


def public_address(url):
    """拒绝凭据、内网和特殊协议；返回规范主机、端口及已经验证的IP，供连接层固定使用。"""
    try:
        parsed=urlsplit(url)
        if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError()
        host=parsed.hostname.encode('idna').decode('ascii')
        port=parsed.port or (443 if parsed.scheme=='https' else 80)
        if port not in (80,443):raise ValueError()
        addresses=list(dict.fromkeys(item[4][0] for item in socket.getaddrinfo(host,port,type=socket.SOCK_STREAM)))
        if not addresses or any(not ipaddress.ip_address(ip).is_global or ipaddress.ip_address(ip).is_multicast for ip in addresses):
            raise ValueError()
        return parsed,host,port,addresses[0]
    except (ValueError,UnicodeError,socket.gaierror):
        raise SourceReadError('blocked_or_unresolved_address') from None


class PinnedHTTP(http.client.HTTPConnection):
    """只连接已检查IP，HTTP Host仍保留真实域名；不依赖全局DNS补丁。"""
    def connect(self):
        self.sock=socket.create_connection((self.pinned_ip,self.port),self.timeout)


class PinnedHTTPS(http.client.HTTPSConnection):
    def connect(self):
        raw=socket.create_connection((self.pinned_ip,self.port),self.timeout)
        try:self.sock=self._context.wrap_socket(raw,server_hostname=self.host)
        except Exception:raw.close();raise


class ArticleText(HTMLParser):
    """排除脚本/样式等内容，保留可见文本；它是文本提取器，不宣称完成网页真实性核验。"""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip=0;self.parts=[]

    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript','svg','template'):self.skip+=1
        if not self.skip and tag in ('p','div','li','h1','h2','h3','br','tr'):self.parts.append('\n')

    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','svg','template') and self.skip:self.skip-=1
        if not self.skip and tag in ('p','div','li','h1','h2','h3','tr'):self.parts.append('\n')

    def handle_data(self,data):
        if not self.skip:self.parts.append(data)


def read_public_html(url, timeout=8, max_bytes=500000):
    """最多3次跳转、500KB正文、有限读取时间；返回完整受限快照，模型只看其中指定片段。"""
    began=time.monotonic();current=url
    for _ in range(4):
        parsed,host,port,ip=public_address(current)
        cls=PinnedHTTPS if parsed.scheme=='https' else PinnedHTTP
        connection=cls(host,port,timeout=timeout)
        connection.pinned_ip=ip
        try:
            # HTTP请求行必须ASCII，保留已有%编码；中文路径/查询先编码，不把原URL直接塞进请求行。
            path=quote(parsed.path or '/',safe="/%:@!$&'()*+,;=-._~")
            if parsed.query:path+='?'+quote(parsed.query,safe="%=&?/:@!$'()*+,;[]-._~")
            connection.request('GET',path,headers={'User-Agent':'CourseLens/0.4 public-source-reader','Accept':'text/html,text/plain'})
            response=connection.getresponse()
            if response.status in (301,302,303,307,308):
                location=response.getheader('Location')
                if not location:raise SourceReadError('redirect_without_location')
                current=urljoin(current,location)
                continue  # 下一轮重新校验域名、IP，不能只验证起始地址。
            if response.status!=200:raise SourceReadError('http_'+str(response.status),response.status in (429,502,503,504))
            content_type=response.getheader('Content-Type','').lower()
            if not any(kind in content_type for kind in ('text/html','text/plain','application/xhtml+xml')):
                raise SourceReadError('unsupported_content_type')
            chunks=[];size=0
            while size<=max_bytes:
                if time.monotonic()-began>20:raise SourceReadError('read_timeout',True)
                chunk=response.read(min(16384,max_bytes+1-size))
                if not chunk:break
                chunks.append(chunk);size+=len(chunk)
            raw=b''.join(chunks);truncated=len(raw)>max_bytes;raw=raw[:max_bytes]
            charset='utf-8'
            if 'charset=' in content_type:charset=content_type.split('charset=',1)[1].split(';')[0].strip(' "\'')
            else:
                # 部分中文机构站只在HTML的meta声明GBK/GB2312，不能一律UTF-8解成乱码。
                declared=re.search(br'charset\s*=\s*[\x22\x27]?([A-Za-z0-9_-]{1,40})',raw[:8192],re.I)
                if declared:charset=declared.group(1).decode('ascii')
            try:decoded=raw.decode(charset,errors='replace')
            except LookupError:decoded=raw.decode('utf-8',errors='replace')
            if 'text/plain' in content_type:text=decoded
            else:
                parser=ArticleText();parser.feed(decoded)
                text='\n'.join(line.strip() for line in ''.join(parser.parts).splitlines() if line.strip())
            if len(text.strip())<30:raise SourceReadError('empty_or_dynamic_page')
            # 对实际保存的正文计算摘要，导出后可重新计算验证，不要求拿到已丢弃的HTML字节。
            return dict(final_url=current,text=text,content_hash=hashlib.sha256(text.encode('utf-8')).hexdigest(),truncated=truncated,
                        fetched_at=datetime.now(timezone.utc).isoformat(),extraction_version='visible-html-v1')
        except SourceReadError:raise
        except (OSError,TimeoutError,http.client.HTTPException,ssl.SSLError):
            raise SourceReadError('network_or_tls_error',True) from None
        finally:connection.close()
    raise SourceReadError('redirect_limit')
