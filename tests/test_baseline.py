"""STEP 13：迁移前固定的正式回归基线，不因换框架而降低参数或证据要求。"""
import copy
import pytest
from pydantic import ValidationError
import archive
from agent_schemas import SearchMaterialsArgs
from investigation_tools import ToolExecutor
from config import agent_limits


@pytest.mark.parametrize('arguments',[{'terms':[]},{'terms':['a']*9},{'args':{'terms':['a']}},{'terms':['x'],'max_results':0}])
def test_tool_parameters_rejected(arguments):
    with pytest.raises(ValidationError):SearchMaterialsArgs.model_validate(arguments)


def test_search_prioritizes_hit_and_keeps_context(make_run,payload):
    subs=[dict(start=0,end=2,text='前一句'),dict(start=2,end=4,text='不要加群，这是反诈教学'),dict(start=4,end=6,text='后一句')]
    rid=make_run(subtitles=subs)
    tools=ToolExecutor(rid,archive.steps(rid)[0]['id'],{**payload,'subtitles':subs},{'model':'fixture','search':False},agent_limits())
    found=tools.search_materials(SearchMaterialsArgs(terms=['加群'],max_results=1,context=1))
    assert found.evidence[0].text=='不要加群，这是反诈教学'
    assert len(found.evidence)==1


def test_personal_review_does_not_change_model_result(make_run):
    rid=make_run();before=copy.deepcopy(archive.detail(rid)['result'])
    archive.patch_run(rid,{'favorite':True,'note':'个人备注'})
    rows=archive.reviews(rid,'marketing_signals','个人判断')
    assert rows[-1]['verdict']=='marketing_signals'
    assert archive.detail(rid)['result']==before
    assert archive.list_runs(favorite=True)['total']==1


def test_exact_search_and_ordinary_percent(make_run):
    make_run(title='Python');make_run(title='Python进阶');make_run(title='100%实战')
    assert archive.list_runs(q='Python')['total']==2
    assert archive.list_runs(q='Python',match_mode='exact')['total']==1
    assert archive.list_runs(q='%')['total']==1
