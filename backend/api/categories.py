"""STEP 5：分类管理和LEFT JOIN统计。计数单位为调查记录，不是独立视频。"""
from fastapi import APIRouter,Depends
from pydantic import BaseModel,Field,field_validator
from sqlalchemy import select,func
from dependencies import auth,get_session
from sqlalchemy.orm import Session
from database import session_scope
from models import Run
from typing import List
from schemas import CategoryResponse, StatisticsResponse
import archive
router=APIRouter(prefix='/categories',tags=['分类'],dependencies=[Depends(auth)])


class CategoryBody(BaseModel):
    name:str=Field(min_length=1,max_length=100)

    @field_validator('name')
    @classmethod
    def clean(cls,value):
        if not value.strip(): raise ValueError('分类名不能为空')
        return value.strip()


@router.get('/statistics',response_model=StatisticsResponse)
def statistics(session:Session=Depends(get_session)):
    unclassified=session.scalar(select(func.count()).select_from(Run).where(Run.deleted==False,Run.category_id.is_(None)))
    return {'unit':'调查记录','categories':archive.categories(session),'unclassified':unclassified}


@router.get('',response_model=List[CategoryResponse])
def list_categories(): return archive.categories()


@router.post('')
def create(data:CategoryBody): return archive.category_write(data.name)


@router.patch('/{category_id}')
def rename(category_id:int,data:CategoryBody): return archive.category_write(data.name,category_id)


@router.delete('/{category_id}')
def delete(category_id:int):
    archive.category_delete(category_id);return {'ok':True}
