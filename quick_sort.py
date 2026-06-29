# AI-FILE: 2026-06-12 13:53, Qoder
"""
快速排序实现
"""

from typing import List


def quick_sort(arr: List[int]) -> List[int]:
    """对整数列表执行快速排序（升序）

    随机基准 + Lomuto 分区，简洁实现。

    Args:
        arr: 待排序的整数列表

    Returns:
        排序后的新列表（不修改原列表）
    """
    # AI-BEGIN: 2026-06-29 14:49, Qoder
    # 说明：<精简为随机基准 Lomuto 分区，只保留一个辅助函数>
    import random

    def _sort(a: List[int], lo: int, hi: int) -> None:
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

    result = arr[:]
    if result:
        _sort(result, 0, len(result) - 1)
    return result
    # AI-END
