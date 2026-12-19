"""خوارزميات البحث عن المسار دون أي اعتماد على واجهة المستخدم."""

from __future__ import annotations

import heapq
import time
from dataclasses import dataclass
from itertools import count
from math import inf
from typing import Callable

from environment import Grid, Position


# تجميع نتيجة موحدة تستخدمها الواجهة والاختبارات.
@dataclass(slots=True)
class SearchResult:
    """نتيجة تنفيذ خوارزمية بحث واحدة."""

    path: list[Position]
    visited_order: list[Position]
    nodes_explored: int
    path_length: int
    total_cost: float
    time_taken: float
    found: bool


# اختيار دالة المسافة المناسبة لاتجاهات الحركة.
def heuristic_distance(
    current: Position, goal: Position, diagonal: bool = False
) -> float:
    """احسب Manhattan أو Octile بما يلائم نوع الحركة."""
    row_delta = abs(current[0] - goal[0])
    col_delta = abs(current[1] - goal[1])
    if diagonal:
        straight = max(row_delta, col_delta) - min(row_delta, col_delta)
        return straight + min(row_delta, col_delta) * 2**0.5
    return float(row_delta + col_delta)


# بناء المسار النهائي من قاموس الآباء.
def _reconstruct_path(
    parents: dict[Position, Position], start: Position, goal: Position
) -> list[Position]:
    """أعد المسار من البداية إلى الهدف."""
    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()
    return path


# تشغيل البحث وتوحيد قياس الزمن والنتيجة.
def _search(
    grid: Grid,
    strategy: str,
    diagonal: bool = False,
    heuristic: str = "Manhattan",
) -> SearchResult:
    """نفّذ استراتيجية البحث المحددة على شبكة المتاهة."""
    grid.validate(allow_equal=True)
    started_at = time.perf_counter()
    start, goal = grid.start, grid.goal
    if start in grid.walls or goal in grid.walls:
        raise ValueError("البداية أو الهدف محجوب بجدار.")
    if start == goal:
        elapsed = (time.perf_counter() - started_at) * 1000.0
        return SearchResult([start], [start], 1, 0, 0.0, elapsed, True)
    if strategy in ("astar", "greedy"):
        expected_heuristic = "octile" if diagonal else "manhattan"
        if heuristic.strip().lower() != expected_heuristic:
            raise ValueError(
                f"استخدم {expected_heuristic.title()} مع إعداد الحركة الحالي."
            )

    # حساب التخمين المطلوب وفق نوع الدالة الإرشادية المختارة.
    def estimate(position: Position) -> float:
        return heuristic_distance(position, goal, diagonal)

    parents: dict[Position, Position] = {}
    best_cost: dict[Position, float] = {start: 0.0}
    visited_order: list[Position] = []
    closed: set[Position] = set()
    sequence = count()
    frontier: list[tuple[float, int, float, Position]] = []

    if strategy == "dfs":
        heapq.heappush(frontier, (0.0, next(sequence), 0.0, start))
    else:
        first_priority = estimate(start) if strategy == "greedy" else 0.0
        heapq.heappush(frontier, (first_priority, next(sequence), 0.0, start))

    found = False
    while frontier:
        _, _, queued_cost, current = heapq.heappop(frontier)
        if current in closed:
            continue
        if queued_cost > best_cost.get(current, inf):
            continue
        closed.add(current)
        visited_order.append(current)
        if current == goal:
            found = True
            break

        for neighbor in grid.get_neighbors(current, diagonal):
            is_diagonal_move = (
                current[0] != neighbor[0] and current[1] != neighbor[1]
            )
            move_cost = grid.step_cost(
                neighbor, diagonal=is_diagonal_move
            )
            candidate_cost = best_cost[current] + move_cost
            if neighbor in closed:
                continue
            if strategy in ("bfs", "dfs") and neighbor in best_cost:
                continue
            if (
                strategy not in ("bfs", "dfs")
                and candidate_cost >= best_cost.get(neighbor, inf)
            ):
                continue

            best_cost[neighbor] = candidate_cost
            parents[neighbor] = current
            if strategy == "bfs":
                priority = float(len(parents))
            elif strategy == "greedy":
                priority = estimate(neighbor)
            elif strategy == "dfs":
                priority = -float(len(parents))
            elif strategy == "astar":
                priority = candidate_cost + estimate(neighbor)
            else:
                priority = candidate_cost
            heapq.heappush(
                frontier,
                (priority, next(sequence), candidate_cost, neighbor),
            )

    elapsed = (time.perf_counter() - started_at) * 1000.0
    path = _reconstruct_path(parents, start, goal) if found else []
    total_cost = best_cost[goal] if found else 0.0
    return SearchResult(
        path=path,
        visited_order=visited_order,
        nodes_explored=len(visited_order),
        path_length=max(0, len(path) - 1),
        total_cost=total_cost,
        time_taken=elapsed,
        found=found,
    )


# إيجاد المسار الأقل تكلفة باستخدام A*.
def astar(
    grid: Grid, diagonal: bool = False, heuristic: str = "Manhattan"
) -> SearchResult:
    """نفّذ A* باستخدام تكلفة المسار والتخمين المتبقي."""
    return _search(grid, "astar", diagonal, heuristic)


# البحث بعرض الشبكة لإيجاد أقصر مسار في الشبكات المنتظمة.
def bfs(grid: Grid, diagonal: bool = False) -> SearchResult:
    """نفّذ BFS بترتيب طبقات الحالات."""
    return _search(grid, "bfs", diagonal)


# البحث بأقل تكلفة فعلية، بما فيها الطين والماء.
def ucs(grid: Grid, diagonal: bool = False) -> SearchResult:
    """نفّذ Uniform Cost Search باستخدام طابور أولوية."""
    return _search(grid, "ucs", diagonal)


# توسيع أقرب حالة للهدف وفق الدالة الإرشادية فقط.
def greedy_best_first(
    grid: Grid, diagonal: bool = False, heuristic: str = "Manhattan"
) -> SearchResult:
    """نفّذ Greedy Best-First دون ضمان أقصر تكلفة."""
    return _search(grid, "greedy", diagonal, heuristic)


# تعميق المسار الحالي قبل تجربة المسارات البديلة.
def dfs(grid: Grid, diagonal: bool = False) -> SearchResult:
    """نفّذ Depth-First Search باستخدام مكدس أولوية."""
    return _search(grid, "dfs", diagonal)


# ربط أسماء الخوارزميات بالدوال التي تنفذها.
ALGORITHMS: dict[str, Callable[..., SearchResult]] = {
    "A*": astar,
    "BFS": bfs,
    "UCS": ucs,
    "Greedy": greedy_best_first,
    "DFS": dfs,
}
