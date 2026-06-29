# AI-FILE: 2026-06-12 13:53, Qoder
"""
快速排序实现
"""

from typing import List


def quick_sort(arr: List[int]) -> List[int]:
    """对整数列表执行快速排序（升序）

    混合高级策略：
    - **三路分区**（Dutch National Flag）：高效处理重复元素，重复越多越快
    - **Median-of-3 选取基准**：避免已排序数组退化到 O(n²)
    - **小数组切插入排序**（< 16 元素）：减少递归开销

    Args:
        arr: 待排序的整数列表

    Returns:
        排序后的新列表（不修改原列表）
    """
    # AI-BEGIN: 2026-06-29 14:15, Qoder
    # 说明：<三路分区 + Median-of-3 + 插排混合，高级快速排序策略>
    INSERTION_THRESHOLD = 16

    def _insertion(a: List[int], lo: int, hi: int) -> None:
        for i in range(lo + 1, hi + 1):
            key = a[i]
            j = i - 1
            while j >= lo and a[j] > key:
                a[j + 1] = a[j]
                j -= 1
            a[j + 1] = key

    def _qsort(a: List[int], lo: int, hi: int) -> None:
        if hi - lo + 1 <= INSERTION_THRESHOLD:
            _insertion(a, lo, hi)
            return

        # Median-of-3 选取基准
        mid = (lo + hi) // 2
        if a[lo] > a[mid]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[lo] > a[hi]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[mid] > a[hi]:
            a[mid], a[hi] = a[hi], a[mid]

        a[lo], a[mid] = a[mid], a[lo]
        pivot = a[lo]

        # 三路分区：[lo, lt-1] < p, [lt, gt] == p, [gt+1, hi] > p
        lt, gt = lo, hi
        i = lo + 1
        while i <= gt:
            if a[i] < pivot:
                a[lt], a[i] = a[i], a[lt]
                lt += 1
                i += 1
            elif a[i] > pivot:
                a[i], a[gt] = a[gt], a[i]
                gt -= 1
            else:
                i += 1

        _qsort(a, lo, lt - 1)
        _qsort(a, gt + 1, hi)

    result = arr[:]
    if result:
        _qsort(result, 0, len(result) - 1)
    return result
    # AI-END
