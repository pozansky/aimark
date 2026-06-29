# AI-FILE: 2026-06-12 13:52, Qoder
"""
冒泡排序实现
"""

from typing import List


def bubble_sort(arr: List[int]) -> List[int]:
    """对整数列表执行冒泡排序（升序）

    Args:
        arr: 待排序的整数列表

    Returns:
        排序后的新列表（不修改原列表）
    """
    # AI-BEGIN: 2026-06-29 14:10, Qoder
    # 说明：<优化：记录最后一次交换位置，跳过已排序尾部>
    n = len(arr)
    result = arr[:]
    last_swap = n - 1

    while last_swap > 0:
        swapped_pos = 0
        for j in range(last_swap):
            if result[j] > result[j + 1]:
                result[j], result[j + 1] = result[j + 1], result[j]
                swapped_pos = j
        last_swap = swapped_pos

    return result
    # AI-END


if __name__ == "__main__":
    # AI-BEGIN: 2026-06-18 11:24, Composer
    # 说明：<新增冒泡排序演示入口>
    samples = [
        [64, 34, 25, 12, 22, 11, 90],
        [5, 1, 4, 2, 8],
        [3, 3, 1, 2],
        [],
        [42],
    ]
    for arr in samples:
        print(f"{arr} -> {bubble_sort(arr)}")
    # AI-END
