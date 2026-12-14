"""STEP 7正式评测入口（不是临时测试脚本）。默认不调用任何模型。

--predictions接收真实或外部保存的模型输出；没有输出时只检查数据和版本，语义效果为未知。
开发/保留样本分开统计，绝不把引文存在率当成营销准确率。
"""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import evidence_from_request, validate_findings, validate_assessment, VALIDATION_VERSION


def evaluate(dataset, predictions=None):
    proposed={p['id']:p for p in predictions or []}
    # 评测结果必须能对应具体输入文件；摘要变动说明样本/预测变过，不能直接比较两次指标。
    import hashlib
    from providers import prompt_metadata
    digest=lambda value:hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    result={'dataset_kind':'标签来源见各样例；默认集为合成样例，不是实际用户视频准确率','dataset_sha256':digest(dataset),
            'predictions_sha256':digest(predictions) if predictions is not None else None,
            'versions':{**prompt_metadata(),'validation':VALIDATION_VERSION},'splits':{}}
    for split in ('development','holdout'):
        items=[row for row in dataset if row['split']==split]
        counts=dict(samples=len(items),predictions=0,structure_valid=0,quotes=0,quotes_matched=0,semantic_correct=0)
        confusion={};gold_positive=0;gold_negative=0;false_positive=0;false_negative=0;abstentions=0
        for row in items:
            pred=proposed.get(row['id'])
            if pred is None: continue
            counts['predictions']+=1
            gold_positive+=row['label']=='marketing_signals';gold_negative+=row['label']=='no_clear_signals'
            raw=pred.get('output',{})
            if not isinstance(raw,dict) or not isinstance(raw.get('findings'),list) or not isinstance(raw.get('assessment'),dict):continue
            counts['structure_valid']+=1
            evidence=evidence_from_request(row['payload'])
            valid,rejected=validate_findings(raw['findings'],evidence)
            counts['quotes']+=min(30,len(raw['findings']));counts['quotes_matched']+=len(valid)
            checked=validate_assessment(raw['assessment'],evidence,valid,rejected)
            pair=row['label']+' -> '+checked['verdict'];confusion[pair]=confusion.get(pair,0)+1
            false_positive+=row['label']=='no_clear_signals' and checked['verdict']=='marketing_signals'
            false_negative+=row['label']=='marketing_signals' and checked['verdict']=='no_clear_signals'
            abstentions+=checked['verdict']=='insufficient_evidence'
            if checked['verdict']==row['label']:counts['semantic_correct']+=1
        denominator=counts['predictions']
        result['splits'][split]={**counts,'structure_rate':counts['structure_valid']/denominator if denominator else None,
            'quote_match_rate':counts['quotes_matched']/counts['quotes'] if counts['quotes'] else None,
            'label_agreement':counts['semantic_correct']/denominator if denominator else None,
            'confusion':confusion,'false_positive':false_positive,'negative_denominator':gold_negative,
            'false_negative':false_negative,'positive_denominator':gold_positive,'abstentions':abstentions,
            'false_positive_rate':false_positive/gold_negative if gold_negative else None,
            'false_negative_rate':false_negative/gold_positive if gold_positive else None}
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='纯离线评测；没有自动付费开关')
    parser.add_argument('--dataset',default=str(Path(__file__).with_name('samples.json')))
    parser.add_argument('--predictions',help='JSON列表，每项包含id与模型原始output')
    parser.add_argument('--output',required=True)
    args=parser.parse_args()
    dataset=json.loads(Path(args.dataset).read_text(encoding='utf-8'))
    predictions=json.loads(Path(args.predictions).read_text(encoding='utf-8')) if args.predictions else None
    Path(args.output).write_text(json.dumps(evaluate(dataset,predictions),ensure_ascii=False,indent=2),encoding='utf-8')
    print('Offline evaluation saved; no provider requests were made.')
