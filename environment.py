"""قواعد شبكة المتاهة وأنواع الخلايا وتكاليف الحركة."""

from __future__ import annotations

from enum import Enum
from math import sqrt
from typing import TypeAlias

Position: TypeAlias = tuple[int, int]


# تعريف أنواع الخلايا وتكلفة المرور على كل نوع.
class Terrain(str, Enum):
    """أنواع الخلايا التي يمكن أن يمر بها الوكيل."""

    EMPTY = "empty"
    WALL = "wall"
    MUD = "mud"
    WATER = "water"
    START = "start"
    GOAL = "goal"


# تكاليف الحركة الأساسية للخلايا القابلة للعبور.
TERRAIN_COSTS: dict[Terrain, float] = {
    Terrain.EMPTY: 1.0,
    Terrain.MUD: 5.0,
    Terrain.WATER: 3.0,
    Terrain.START: 1.0,
    Terrain.GOAL: 1.0,
}


# تمثيل بيئة البحث والتحقق من قواعدها.
class Grid:
    """شبكة متاهة مستقلة عن واجهة المستخدم."""

    # إنشاء شبكة بحجم صالح ونقطتي بداية ونهاية افتراضيتين.
    def __init__(
        self,
        rows: int = 20,
        cols: int = 20,
        start: Position = (0, 0),
        goal: Position | None = None,
    ) -> None:
        """أنشئ شبكة وحدد البداية والهدف."""
        self.rows = rows
        self.cols = cols
        self.start = start
        self.goal = goal if goal is not None else (rows - 1, cols - 1)
        self.walls: set[Position] = set()
        self.terrain: dict[Position, Terrain] = {}
        self.validate()

    # التأكد من أن الإحداثيات تقع داخل حدود الشبكة.
    def is_valid(self, position: Position) -> bool:
        """أعد True إذا كانت الإحداثيات داخل الشبكة."""
        row, col = position
        return 0 <= row < self.rows and 0 <= col < self.cols

    # التحقق من إعدادات الشبكة والخلايا قبل استخدامها.
    def validate(self, allow_equal: bool = False) -> None:
        """ارفض الأبعاد أو المواقع غير الصالحة."""
        if not isinstance(self.rows, int) or not isinstance(self.cols, int):
            raise ValueError("يجب أن تكون أبعاد الشبكة أعدادًا صحيحة.")
        if self.rows < 2 or self.cols < 2:
            raise ValueError("يجب ألا يقل كل بُعد عن خليتين.")
        if not self.is_valid(self.start) or not self.is_valid(self.goal):
            raise ValueError("يجب أن تقع البداية والهدف داخل حدود الشبكة.")
        if self.start == self.goal and not allow_equal:
            raise ValueError("يجب أن تختلف نقطة البداية عن الهدف.")
        if self.start in self.walls or self.goal in self.walls:
            raise ValueError("لا يمكن وضع جدار على البداية أو الهدف.")
        if any(not self.is_valid(position) for position in self.walls):
            raise ValueError("يوجد جدار خارج حدود الشبكة.")

    # منع وضع جدار على البداية أو الهدف.
    def set_wall(self, position: Position) -> None:
        """أضف جدارًا بعد التحقق من موقعه."""
        self._validate_position(position)
        if position in (self.start, self.goal):
            raise ValueError("لا يمكن وضع جدار على البداية أو الهدف.")
        self.walls.add(position)
        self.terrain.pop(position, None)

    # إزالة جدار من الموقع المحدد إن وُجد.
    def remove_wall(self, position: Position) -> None:
        """أزل الجدار من موقع صالح."""
        self._validate_position(position)
        self.walls.discard(position)

    # تعيين أرضية موزونة دون استبدال البداية أو الهدف.
    def set_terrain(self, position: Position, terrain: Terrain) -> None:
        """ضع طينًا أو ماءً في خلية فارغة."""
        self._validate_position(position)
        if position in (self.start, self.goal):
            raise ValueError("لا يمكن تغيير أرضية البداية أو الهدف.")
        if position in self.walls:
            raise ValueError("أزل الجدار قبل تغيير نوع الأرضية.")
        if terrain not in (Terrain.MUD, Terrain.WATER):
            raise ValueError("نوع الأرضية يجب أن يكون طينًا أو ماءً.")
        self.terrain[position] = terrain

    # إعادة خلية إلى أرضيتها العادية.
    def clear_terrain(self, position: Position) -> None:
        """أزل الأرضية الموزونة من موقع صالح."""
        self._validate_position(position)
        self.terrain.pop(position, None)

    # حساب تكلفة الانتقال إلى خلية مجاورة.
    def step_cost(self, position: Position, diagonal: bool = False) -> float:
        """أعد تكلفة دخول الخلية مع دعم الحركة القطرية."""
        self._validate_position(position)
        if position in self.walls:
            raise ValueError("لا يمكن الانتقال إلى خلية جدار.")
        cell_type = self.terrain.get(position, Terrain.EMPTY)
        multiplier = sqrt(2) if diagonal else 1.0
        return TERRAIN_COSTS[cell_type] * multiplier

    # إرجاع الجيران المسموحين مع منع قطع زوايا الجدران.
    def get_neighbors(
        self, position: Position, diagonal: bool = False
    ) -> list[Position]:
        """أعد الخلايا المجاورة القابلة للوصول."""
        self._validate_position(position)
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        if diagonal:
            directions.extend([(-1, -1), (-1, 1), (1, -1), (1, 1)])

        neighbors: list[Position] = []
        row, col = position
        for row_step, col_step in directions:
            neighbor = (row + row_step, col + col_step)
            if not self.is_valid(neighbor) or neighbor in self.walls:
                continue
            if row_step and col_step:
                side_a = (row + row_step, col)
                side_b = (row, col + col_step)
                if side_a in self.walls or side_b in self.walls:
                    continue
            neighbors.append(neighbor)
        return neighbors

    # مسح الجدران والأرضيات الموزونة مع إبقاء البداية والهدف.
    def clear_obstacles(self) -> None:
        """أزل كل الجدران والأرضيات الموزونة."""
        self.walls.clear()
        self.terrain.clear()

    # تغيير حجم الشبكة مع إعادة ضبط المواقع والعوائق.
    def resize(self, rows: int, cols: int) -> None:
        """أنشئ شبكة جديدة بالحجم المطلوب."""
        replacement = Grid(rows, cols)
        self.rows = replacement.rows
        self.cols = replacement.cols
        self.start = replacement.start
        self.goal = replacement.goal
        self.walls.clear()
        self.terrain.clear()

    # توحيد التحقق من مواقع عمليات تعديل الخلايا.
    def _validate_position(self, position: Position) -> None:
        """ارفض أي موقع خارج حدود الشبكة."""
        if not self.is_valid(position):
            raise ValueError(f"الموقع {position} خارج حدود الشبكة.")
