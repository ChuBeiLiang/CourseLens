"""评测口径的离线回归；这些fixture不作为真实模型准确率。"""
import copy
import pytest
from agent_validation import empty_report
from evaluation.evaluate_agent import evaluate,collect_saved_predictions


def sample(payload,identifier='case',expected='marketing_signals'):
    return dict(id=identifier,split='holdout',label_source='human_reviewed_fixture',payload=payload,
                expected={'marketing':[expected]})


def prediction(row,verdict,**extra):
    report=empty_report('测试报告').model_dump();report['marketing']['verdict']=verdict
    return dict(id=row['id'],mode='langgraph',export=dict(payload=row['payload'],
        result=dict(agent_results=report,evidence=[],findings=[],usage={'agent':{'total_tokens':None,'cost':None}}),**extra))


def test_false_positives_negatives_and_abstention_are_distinct(payload):
    rows=[sample(payload,'fp','no_clear_signals'),sample(payload,'fn'),sample(payload,'abstain'),sample(payload,'missing')]
    predictions=[prediction(rows[0],'marketing_signals'),prediction(rows[1],'no_clear_signals'),prediction(rows[2],'insufficient_evidence')]
    result=evaluate(rows,predictions)
    value=result['modes']['langgraph']['holdout'];binary=value['marketing_binary']
    assert binary['false_positive']==binary['false_negative']==binary['abstained_positive']==1
    assert binary['false_positive_rate']==1 and binary['false_negative_rate']==.5 and binary['missed_positive_rate']==1
    assert value['missing_predictions']==1 and value['unknown_token_records']==3
    assert value['known_total_tokens'] is None
    assert result['dataset_kind']=='user_supplied'


def test_material_and_supplement_mismatch_are_excluded(payload):
    row=sample(payload);record=prediction(row,'marketing_signals',supplements=[{'text':'新材料','source':'课程介绍'}])
    value=evaluate([row],[record])['modes']['langgraph']['holdout']
    assert value['material_mismatch']==1 and value['predictions']==0
    row['supplements']=[{'text':'新材料','source':'课程介绍'}]
    assert evaluate([row],[record])['modes']['langgraph']['holdout']['predictions']==1
    record['export']['payload']=copy.deepcopy(payload);record['export']['payload']['title']='不同标题'
    assert evaluate([row],[record])['modes']['langgraph']['holdout']['material_mismatch']==1


def test_duplicate_predictions_are_rejected(payload):
    row=sample(payload);record=prediction(row,'marketing_signals')
    with pytest.raises(ValueError,match='重复'):evaluate([row],[record,record])


def test_from_db_does_not_pair_supplemented_runs_with_original_only_dataset(make_run,payload,monkeypatch):
    from database import session_scope
    from models import RunSupplement
    import archive
    monkeypatch.setenv('INVESTIGATION_MODE','langgraph');rid=make_run()
    archive.save(rid,status='completed')
    with session_scope(True) as s:s.add(RunSupplement(run_id=rid,text='新增姓名',source='课程介绍',created=archive.now()))
    row=sample(payload)
    assert collect_saved_predictions([row])==[]
    row['supplements']=[{'text':'新增姓名','source':'课程介绍'}]
    records=collect_saved_predictions([row])
    assert len(records)==1 and records[0]['export']['supplements'][0]['text']=='新增姓名'
