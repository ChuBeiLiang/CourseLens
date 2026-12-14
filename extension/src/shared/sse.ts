/** STEP 13：流式fetch拿到的是任意字节块，不能假定一块就是一个事件。
 * TextDecoder负责跨块UTF-8；本解析器负责跨块SSE行/事件，支持CRLF和多行data。
 */
export interface SSEFrame {id:string;event:string;data:string}
export class SSEParser {
 private buffer='';
 constructor(private receive:(frame:SSEFrame)=>void,private heartbeat:()=>void=()=>{}){}
 feed(text:string){
  this.buffer+=text;if(this.buffer.length>256000)throw new Error('进度消息过长');
  let separator:RegExpExecArray|null;
  while((separator=/\r?\n\r?\n/.exec(this.buffer))){
   const raw=this.buffer.slice(0,separator.index);this.buffer=this.buffer.slice(separator.index+separator[0].length);
   let id='',event='message';const data:string[]=[];
   for(const line of raw.split(/\r?\n/)){
    if(line.startsWith(':')){this.heartbeat();continue;}
    const colon=line.indexOf(':'),field=colon<0?line:line.slice(0,colon),value=colon<0?'':line.slice(colon+1).replace(/^ /,'');
    if(field==='id'&&!value.includes('\0'))id=value;else if(field==='event')event=value;else if(field==='data')data.push(value);
   }
   if(data.length)this.receive({id,event,data:data.join('\n')});
  }
 }
}
