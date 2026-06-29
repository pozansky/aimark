# AI-FILE: 2026-06-12 13:53, Qoder
"""
快速排序实现
"""

import random
from typing import List


# AI-BEGIN: 2026-06-29 15:24, Qoder
# 说明：<规范化：import 置顶、_sort 提到模块级、新增 __main__ 入口>
def _sort(a: List[int], lo: int, hi: int) -> None:
    """Lomuto 分区 + 随机基准，原地排序 a[lo..hi]。"""
    if lo >= hi:
        return
    pivot_idx = random.randint(lo, hi)
    a[pivot_idx], a[hi] = a[hi], a[pivot_idx]
    pivot = a[hi]

    i = lo
    for j in range(lo, hi):
        if a[j] <= pivot:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]

    _sort(a, lo, i - 1)
    _sort(a, i + 1, hi)


def quick_sort(arr: List[int]) -> List[int]:
    """对整数列表执行快速排序（升序）。

    随机基准 + Lomuto 分区，不修改原列表。

    Args:
        arr: 待排序的整数列表

    Returns:
        排序后的新列表
    """
    result = arr[:]
    if result:
        _sort(result, 0, len(result) - 1)
    return result
# AI-END


if __name__ == "__main__":
    # AI-BEGIN: 2026-06-29 15:24, Qoder
    # 说明：<新增快速排序演示入口>
    samples = [
        [64, 34, 25, 12, 22, 11, 90],
        [5, 1, 4, 2, 8],
        [3, 3, 1, 2],
        [],
        [42],
    ]
    for arr in samples:
        print(f"{arr} -> {quick_sort(arr)}")
    # AI-END
