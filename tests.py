"""اختبارات قواعد الشبكة وخوارزميات البحث وتوليد المتاهة."""

from __future__ import annotations

import unittest

from algorithms import astar, bfs, dfs, greedy_best_first, ucs
from environment import Grid, Terrain
from maze_gen import generate_maze


# التحقق من صحة قواعد الخلايا وحدود الشبكة.
class GridTests(unittest.TestCase):
    """اختبارات التحقق من بيئة المتاهة."""

    # التأكد من رفض أبعاد الشبكة غير الصالحة.
    def test_rejects_tiny_grid_and_equal_endpoints(self) -> None:
        with self.assertRaises(ValueError):
            Grid(1, 5)
        with self.assertRaises(ValueError):
            Grid(5, 5, start=(1, 1), goal=(1, 1))

    # التأكد من منع العوائق على البداية والهدف.
    def test_protects_start_and_goal(self) -> None:
        grid = Grid(5, 5)
        with self.assertRaises(ValueError):
            grid.set_wall(grid.start)
        with self.assertRaises(ValueError):
            grid.set_terrain(grid.goal, Terrain.MUD)

    # التأكد من تكلفة الأراضي الموزونة والحركة القطرية.
    def test_weighted_terrain_costs(self) -> None:
        grid = Grid(5, 5)
        grid.set_terrain((1, 1), Terrain.MUD)
        grid.set_terrain((1, 2), Terrain.WATER)
        self.assertEqual(grid.step_cost((1, 1)), 5.0)
        self.assertEqual(grid.step_cost((1, 2)), 3.0)
        self.assertAlmostEqual(grid.step_cost((1, 2), diagonal=True), 3 * 2**0.5)


# التحقق من جودة نتائج خوارزميات البحث.
class SearchTests(unittest.TestCase):
    """اختبارات المسارات والتكاليف للخوارزميات الخمس."""

    # مقارنة تكلفة BFS وUCS وA* على شبكة غير موزونة.
    def test_optimal_algorithms_agree_on_uniform_grid(self) -> None:
        grid = Grid(8, 9)
        for position in ((1, 3), (2, 3), (3, 3), (5, 6), (6, 6)):
            grid.set_wall(position)
        results = [bfs(grid), ucs(grid), astar(grid)]
        self.assertTrue(all(result.found for result in results))
        self.assertEqual(len({result.total_cost for result in results}), 1)

    # مقارنة A* وUCS عند تفعيل الحركة القطرية والتخمين الموافق لها.
    def test_diagonal_astar_matches_ucs(self) -> None:
        grid = Grid(7, 7)
        grid.set_wall((2, 2))
        grid.set_wall((3, 2))
        a_star_result = astar(grid, diagonal=True, heuristic="Octile")
        ucs_result = ucs(grid, diagonal=True)
        self.assertTrue(a_star_result.found)
        self.assertAlmostEqual(a_star_result.total_cost, ucs_result.total_cost)
        with self.assertRaises(ValueError):
            astar(grid, diagonal=True, heuristic="Manhattan")

    # التحقق من أن البحث الموزون يتجنب الطين عند وجود بديل أرخص.
    def test_weighted_search_finds_lower_cost_route(self) -> None:
        grid = Grid(5, 5, start=(2, 0), goal=(2, 4))
        for col in range(1, 4):
            grid.set_terrain((2, col), Terrain.MUD)
        result = astar(grid)
        self.assertTrue(result.found)
        self.assertLess(result.total_cost, 15.0)
        self.assertEqual(result.path[0], grid.start)
        self.assertEqual(result.path[-1], grid.goal)

    # التأكد من أن كل خوارزمية تعيد مسارًا صالحًا على شبكة مفتوحة.
    def test_every_algorithm_finds_route(self) -> None:
        grid = Grid(6, 7)
        for algorithm in (astar, bfs, ucs, greedy_best_first, dfs):
            result = algorithm(grid)
            self.assertTrue(result.found, algorithm.__name__)
            self.assertEqual(result.path[0], grid.start)
            self.assertEqual(result.path[-1], grid.goal)
            self.assertEqual(result.path_length, len(result.path) - 1)

    # التأكد من إرجاع نتيجة واضحة عندما يكون الهدف معزولًا.
    def test_no_path_result(self) -> None:
        grid = Grid(5, 5)
        grid.set_wall((3, 4))
        grid.set_wall((4, 3))
        for algorithm in (astar, bfs, ucs, greedy_best_first, dfs):
            result = algorithm(grid)
            self.assertFalse(result.found)
            self.assertEqual(result.path, [])
            self.assertEqual(result.path_length, 0)

    # التحقق من معالجة البداية والهدف المتطابقين عند استدعاء الخوارزمية.
    def test_start_is_goal_edge_case(self) -> None:
        grid = Grid(3, 3)
        grid.goal = grid.start
        result = astar(grid)
        self.assertTrue(result.found)
        self.assertEqual(result.path, [grid.start])
        self.assertEqual(result.total_cost, 0.0)


# اختبار المولد للتأكد من احترام الكثافة وضمان الحل.
class MazeGenerationTests(unittest.TestCase):
    """اختبارات توليد المتاهة القابلة للحل."""

    # توليد متاهات ببذرة ثابتة لتسهيل إعادة الاختبار.
    def test_generator_guarantees_solvable_grid(self) -> None:
        grid = Grid(15, 17)
        generate_maze(grid, density=0.25, ensure_solvable=True, seed=7)
        self.assertTrue(astar(grid).found)
        self.assertNotIn(grid.start, grid.walls)
        self.assertNotIn(grid.goal, grid.walls)

    # رفض قيم كثافة الجدران الخارجة عن النطاق.
    def test_generator_rejects_invalid_density(self) -> None:
        with self.assertRaises(ValueError):
            generate_maze(Grid(5, 5), density=0.9)


# تشغيل مجموعة الاختبارات عند استدعاء الملف مباشرة.
if __name__ == "__main__":
    unittest.main(verbosity=2)
