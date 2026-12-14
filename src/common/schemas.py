from typing import Annotated

from fastapi import Depends, Query
from pydantic import BaseModel, ConfigDict, create_model


class Schema(BaseModel):
    """Base of every schema; can be built from an ORM object."""

    model_config = ConfigDict(from_attributes=True)


class PatchSchema(Schema):
    """Base of PATCH bodies: only the fields the client sent are changed."""

    def changes(self) -> dict:
        return self.model_dump(exclude_unset=True)


def partial(model: type[BaseModel]) -> type[PatchSchema]:
    """A PATCH base made from a create schema: same fields and checks, none required.

    Use it as a base class: `class CategoryUpdate(partial(CategoryCreate)): ...`.
    A field left out of the body is not changed; an explicit null is rejected with 422
    unless the field's own type allows None.
    """
    fields = {}
    for name, info in model.model_fields.items():
        annotation = info.annotation
        if info.metadata:  # keep constraints such as max_length and validators
            annotation = Annotated[(annotation, *info.metadata)]
        fields[name] = (annotation, None)
    return create_model(f"Partial{model.__name__}", __base__=PatchSchema, **fields)


class Page[T](Schema):
    items: list[T]
    total: int
    page: int
    size: int


class PageParams:
    def __init__(
        self,
        page: Annotated[int, Query(ge=1, le=10_000)] = 1,
        size: Annotated[int, Query(ge=1, le=100)] = 20,
    ) -> None:
        self.page = page
        self.size = size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


PageDep = Annotated[PageParams, Depends()]
SearchDep = Annotated[str | None, Query(max_length=100)]
