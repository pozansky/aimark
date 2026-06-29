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
    # AI-BEGIN: 2026-06-12 13:52, Qoder
    # 说明：<实现基础冒泡排序，含提前终止优化>
    n = len(arr)
    # 复制一份，避免修改原列表
    result = arr[:]

    for i in range(n):
        swapped = False
        for j in range(n - 1 - i):
            if result[j] > result[j + 1]:
                result[j], result[j + 1] = result[j + 1], result[j]
                swapped = True
        # 如果没有发生交换，说明已有序，提前退出
        if not swapped:
            break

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
