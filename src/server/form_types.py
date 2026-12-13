"""用于 FastAPI 表单参数的可复用表单类型别名。"""

from fastapi import Form

from repoingest.utils.compat_typing import Annotated, TypeAlias

StrForm: TypeAlias = Annotated[str, Form(...)]
IntForm: TypeAlias = Annotated[int, Form(...)]