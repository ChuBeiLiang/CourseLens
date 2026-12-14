"""STEP 7：把用户人工复核导出为评测材料；同视频及分P固定进入同一split，避免泄漏。"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from database import session_scope
from models import Run,Review


def export_reviews():
    with session_scope() as s:
        result=[]
        for run in s.scalars(select(Run).where(Run.deleted==False)):
            latest=s.scalar(select(Review).where(Review.run_id==run.id).order_by(Review.id.desc()).limit(1))
            if latest:
                held=int(hashlib.sha256(run.video_url.encode()).hexdigest(),16)%5==0
                result.append(dict(id=run.id,split='holdout' if held else 'development',label=latest.verdict,
                                   label_source='user_review',review_id=latest.id,payload=run.payload))
        return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args()
    Path(args.output).write_text(json.dumps(export_reviews(),ensure_ascii=False,indent=2),encoding='utf-8')
