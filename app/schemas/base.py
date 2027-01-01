from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    """响应字段统一驼峰；入参同时接受驼峰和下划线（populate_by_name）。"""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
