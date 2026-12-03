from pydantic import BaseModel, ConfigDict, Field


class Valve(BaseModel):
    label: str
    edge: tuple[str, str]
    closed: bool


class Overpass(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from")
    to: str
    crosses: list[tuple[str, str]]


class Style(BaseModel):
    font: int = Field(0, ge=0, le=2)
    line_width: int = Field(3, ge=2, le=4)
    tint: tuple[int, int, int] = (250, 246, 238)
    closed_share: float = 0.3


class Scene(BaseModel):
    grid: tuple[int, int]
    nodes: dict[str, tuple[int, int]]
    edges: list[tuple[str, str]]
    overpasses: list[Overpass] = []
    source: str
    fixtures: dict[str, str]
    valves: list[Valve]
    style: Style = Style()
    names: dict[str, str] = {}
