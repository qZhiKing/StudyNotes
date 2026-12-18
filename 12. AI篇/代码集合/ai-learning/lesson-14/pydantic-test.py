from typing import Literal

from pydantic import BaseModel, Field


class User(BaseModel):
    name: str = Field(min_length=1, max_length=30, description="用户姓名")
    age: int = Field(ge=0, le=120, description="用户年龄")
    sex: Literal["male", "female"] = Field(description="用户性别")


# class User(BaseModel):
#     name: str
#     age: int
#     is_active: bool


# user = User(name="Tom", age=25, is_active=True)
# print(user.name)
schema = User.model_json_schema()
print(schema)
