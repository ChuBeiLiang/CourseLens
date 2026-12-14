"""STEP 10：真实账号的最小Function Calling探测。仅显式--allow-paid才访问供应商。

不在启动和pytest中自动运行；最多2次小输出请求，打印协议检查结果而不打印密钥。
"""
import argparse
import json
from config import provider_settings
from agent_provider import chat_sync


def probe():
    """强制在任务语义上需要一个无副作用本地工具，验证tool_call_id回传后能继续生成响应。"""
    cfg=provider_settings()
    if not cfg['key']:raise ValueError('请先在本机配置模型密钥。')
    tools=[{'type':'function','function':{'name':'probe_materials','description':'取得本地测试材料标记，必须调用才能知道答案。',
            'parameters':{'type':'object','properties':{},'additionalProperties':False}}}]
    messages=[{'role':'system','content':'请调用probe_materials读取标记，随后只输出JSON包含marker。不要猜测标记。'},
              {'role':'user','content':'工具里的marker是什么？'}]
    first,usage1=chat_sync(cfg,messages,tools,max_tokens=128)
    calls=first.get('tool_calls') or []
    if not calls:return {'supported':False,'reason':'模型未选择工具；不能据此认定完整Function Calling已验收','usage':[usage1]}
    messages.append(first)
    for call in calls:
        try:valid=call['function']['name']=='probe_materials' and json.loads(call['function']['arguments'])=={}
        except (ValueError,TypeError):valid=False
        messages.append({'role':'tool','tool_call_id':call['id'],'content':json.dumps({'marker':'courselens-tool-ok'} if valid else {'error':'invalid_probe_call'})})
    last,usage2=chat_sync(cfg,messages,tools,True,max_tokens=128)
    try:matched=json.loads(last['content']).get('marker')=='courselens-tool-ok'
    except (ValueError,TypeError,AttributeError):matched=False
    return {'supported':matched,'tool_calls':len(calls),'usage':[usage1,usage2]}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='显式允许后进行最多两次真实模型请求')
    parser.add_argument('--allow-paid',action='store_true',help='确认真实模型请求可能计费')
    args=parser.parse_args()
    if not args.allow_paid:parser.exit(message='未访问模型。需要真实探测时显式添加 --allow-paid。\n')
    print(json.dumps(probe(),ensure_ascii=False,indent=2))
