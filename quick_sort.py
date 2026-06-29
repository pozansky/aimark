# AI-FILE: 2026-06-12 13:53, Qoder
"""
快速排序实现
"""

from typing import List


def quick_sort(arr: List[int]) -> List[int]:
    """对整数列表执行快速排序（升序）

    使用随机基准 + Lomuto 分区，平均 O(n log n)

    Args:
        arr: 待排序的整数列表

    Returns:
        排序后的新列表（不修改原列表）
    """
    # AI-BEGIN: 2026-06-29 14:07, Qoder
    # 说明：<改为随机基准 Lomuto 分区，尾递归优化>
    import random

    def _partition(a: List[int], low: int, high: int) -> int:
        pivot_idx = random.randint(low, high)
        a[pivot_idx], a[high] = a[high], a[pivot_idx]
        pivot = a[high]
        i = low
        for j in range(low, high):
            if a[j] <= pivot:
                a[i], a[j] = a[j], a[i]
                i += 1
        a[i], a[high] = a[high], a[i]
        return i

    def _qs(a: List[int], low: int, high: int) -> None:
        while low < high:
            p = _partition(a, low, high)
            if p - low < high - p:
                _qs(a, low, p - 1)
                low = p + 1
            else:
                _qs(a, p + 1, high)
                high = p - 1

    result = arr[:]
    if result:
        _qs(result, 0, len(result) - 1)
    return result
    # AI-END
