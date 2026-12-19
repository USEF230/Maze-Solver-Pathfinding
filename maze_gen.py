"""إنشاء متاهات عشوائية مع خيار ضمان وجود مسار."""

from __future__ import annotations

import random
from collections import deque

from environment import Grid, Position


# البحث عن اتصال بين البداية والهدف دون اعتماد على خوارزميات الواجهة.
def _has_path(grid: Grid) -> bool:
    """أعد True إذا كان الهدف قابلًا للوصول."""
    queue = deque([grid.start])
    reached = {grid.start}
    while queue:
        current = queue.popleft()
        if current == grid.goal:
            return True
        for neighbor in grid.get_neighbors(current):
            if neighbor not in reached:
                reached.add(neighbor)
                queue.append(neighbor)
    return False


# فتح ممر متصل بين البداية والهدف عند الحاجة.
def _carve_connection(grid: Grid, rng: random.Random) -> None:
    """أزل جدران مسار عشوائي متصل بين الطرفين."""
    current = grid.start
    grid.walls.discard(current)
    while current != grid.goal:
        row, col = current
        row_options = [row + (1 if grid.goal[0] > row else -1)] if row != grid.goal[0] else []
        col_options = [col + (1 if grid.goal[1] > col else -1)] if col != grid.goal[1] else []
        candidates: list[Position] = []
        if row_options:
            candidates.append((row_options[0], col))
        if col_options:
            candidates.append((row, col_options[0]))
        current = rng.choice(candidates)
        grid.walls.discard(current)


# توليد ممرات متاهة باستخدام خوارزمية recursive backtracker.
def _recursive_backtracker(grid: Grid, rng: random.Random) -> None:
    """أنشئ ممرات متصلة على شبكة خلايا متبادلة."""
    grid.walls = {
        (row, col)
        for row in range(grid.rows)
        for col in range(grid.cols)
        if (row, col) not in (grid.start, grid.goal)
    }

    # اختيار خلية ابتدائية قريبة من نقطة البداية.
    start_cell = (grid.start[0] // 2 * 2, grid.start[1] // 2 * 2)
    start_cell = (min(start_cell[0], grid.rows - 1), min(start_cell[1], grid.cols - 1))
    visited: set[Position] = set()
    grid.walls.discard(start_cell)

    # زيارة خلية ثم الرجوع عندما تنتهي خياراتها غير المستكشفة.
    def visit(cell: Position) -> None:
        """احفر ممرًا عشوائيًا واستكشف الخلايا المجاورة بعمق."""
        visited.add(cell)
        row, col = cell
        choices = []
        for row_step, col_step in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            neighbor = (row + row_step, col + col_step)
            if (
                0 <= neighbor[0] < grid.rows
                and 0 <= neighbor[1] < grid.cols
                and neighbor not in visited
            ):
                choices.append(neighbor)
        rng.shuffle(choices)
        for next_cell in choices:
            if next_cell in visited:
                continue
            wall_between = ((row + next_cell[0]) // 2, (col + next_cell[1]) // 2)
            grid.walls.discard(wall_between)
            grid.walls.discard(next_cell)
            visit(next_cell)

    visit(start_cell)

    grid.walls.discard(grid.start)
    grid.walls.discard(grid.goal)


# إنشاء متاهة قابلة للعب وإضافة جدران عشوائية.
def generate_maze(
    grid: Grid,
    density: float = 0.18,
    ensure_solvable: bool = True,
    seed: int | None = None,
) -> None:
    """عدّل الشبكة لإنشاء متاهة بانتشار جدران قابل للضبط."""
    if not 0.0 <= density <= 0.65:
        raise ValueError("كثافة الجدران يجب أن تكون بين 0 و0.65.")
    grid.validate()
    rng = random.Random(seed)
    grid.terrain.clear()
    _recursive_backtracker(grid, rng)

    candidates = [
        (row, col)
        for row in range(grid.rows)
        for col in range(grid.cols)
        if (row, col) not in (grid.start, grid.goal)
    ]
    for position in candidates:
        if rng.random() < density:
            grid.walls.add(position)

    if ensure_solvable and not _has_path(grid):
        _carve_connection(grid, rng)
