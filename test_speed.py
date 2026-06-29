# -*- coding: utf-8 -*-
"""
完整图像处理工具箱
总代码行数：约500行
环境安装：pip install opencv-python numpy matplotlib
"""
import cv2
import numpy as np
import matplotlib.pyplot as plt
import os
from typing import Tuple, List, Dict

# ===================== 全局配置 =====================
plt.rcParams["font.sans-serif"] = ["SimHei"]  # 中文显示
plt.rcParams["axes.unicode_minus"] = False
SUPPORT_SUFFIX = (".jpg", ".jpeg", ".png", ".bmp", ".tiff")
SAVE_DIR = "./output_img"
if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)


class ImageProcessor:
    """图像处理核心类，封装全部图像操作接口"""
    def __init__(self, img_path: str = None):
        self.img_path = img_path
        self.origin_img = None  # 原始BGR图像
        self.rgb_img = None     # RGB格式图像(matplotlib用)
        self.gray_img = None    # 灰度图
        self.h, self.w, self.c = 0, 0, 0

    def load_image(self, path: str) -> bool:
        """加载图像，预生成灰度图，RGB 副本按需延迟生成"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<优化加载流程：格式预检、中文路径兼容、延迟 RGB 转换>
        path = os.path.normpath(path)
        ext = os.path.splitext(path)[1].lower()
        if ext not in SUPPORT_SUFFIX:
            print(f"[错误] 不支持的图像格式: {ext}")
            return False
        if not os.path.isfile(path):
            print(f"[错误] 文件不存在: {path}")
            return False

        # imdecode + fromfile 兼容 Windows 中文路径，比 imread 更可靠
        img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            print(f"[错误] 图像读取失败，文件损坏或格式不支持: {path}")
            return False

        self.img_path = path
        self.origin_img = img
        self.rgb_img = None
        self.h, self.w, self.c = img.shape
        self.gray_img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        print(f"[加载成功] 尺寸: {self.w}×{self.h}, 通道数: {self.c}")
        return True
        # AI-END

    def get_rgb(self) -> np.ndarray:
        """返回 RGB 格式副本，供 matplotlib 显示（首次调用时转换并缓存）"""
        if self.origin_img is None:
            raise RuntimeError("请先调用 load_image 加载图像")
        if self.rgb_img is None:
            self.rgb_img = cv2.cvtColor(self.origin_img, cv2.COLOR_BGR2RGB)
        return self.rgb_img.copy()

    def save_img(self, img: np.ndarray, name: str) -> str:
        """保存处理后图像到output文件夹"""
        save_path = os.path.join(SAVE_DIR, f"{name}.png")
        cv2.imwrite(save_path, img)
        print(f"[保存] {save_path}")
        return save_path

    def show_compare(self, img_list: List[np.ndarray], title_list: List[str], row: int = 1):
        """批量展示多张图像对比"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<修复 col 计算，防止越界>
        col = (len(img_list) + row - 1) // row  # 向上取整，防止图片数不能被row整除时越界
        plt.figure(figsize=(5 * col, 5 * row))
        for idx, (img, title) in enumerate(zip(img_list, title_list)):
            plt.subplot(row, col, idx + 1)
            if len(img.shape) == 3:
                disp = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                plt.imshow(disp)
            else:
                plt.imshow(img, cmap="gray")
            plt.title(title, fontsize=12)
            plt.axis("off")
        plt.tight_layout()
        plt.show()
        # AI-END

    # ===================== 基础色彩处理 =====================
    def get_gray(self) -> np.ndarray:
        """返回灰度图"""
        return self.gray_img.copy()

    def binarize(self, thresh: int = 127, max_val: int = 255, mode=cv2.THRESH_BINARY) -> np.ndarray:
        """固定阈值二值化"""
        _, bin_img = cv2.threshold(self.gray_img, thresh, max_val, mode)
        return bin_img

    def adaptive_binarize(self, block_size: int = 15, c: int = 3) -> np.ndarray:
        """自适应阈值二值化，适合光照不均图像"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 block_size 奇偶校验，自动修正为奇数>
        if block_size % 2 == 0:
            block_size += 1
            print(f"[提示] block_size 已自动调整为奇数: {block_size}")
        adapt_bin = cv2.adaptiveThreshold(
            self.gray_img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, block_size, c
        )
        return adapt_bin
        # AI-END

    def gamma_correct(self, gamma: float = 0.6) -> np.ndarray:
        """Gamma校正，调节图像明暗"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 gamma <= 0 的校验，防止除零错误>
        if gamma <= 0:
            raise ValueError(f"gamma 必须大于 0，当前值: {gamma}")
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        gamma_img = cv2.LUT(self.origin_img, table)
        return gamma_img
        # AI-END

    def hist_equalize(self, clip_limit: float = 2.0,
                       tile_size: int = 8) -> Tuple[np.ndarray, np.ndarray]:
        """全局直方图均衡化 + 自适应均衡化CLAHE

        Args:
            clip_limit: CLAHE 对比度限制，默认2.0
            tile_size: CLAHE 分块大小，默认8
        """
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 CLAHE 参数 clip_limit 和 tile_size，去除硬编码>
        eq_gray = cv2.equalizeHist(self.gray_img)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(tile_size, tile_size))
        clahe_gray = clahe.apply(self.gray_img)
        return eq_gray, clahe_gray
        # AI-END

    # ===================== 滤波降噪模块 =====================
    def blur_all(self, kernel_size: int = 5, sigmaX: float = 0, sigmaY: float = None,
                  bilateral_d: int = 9, sigma_color: float = 75,
                  sigma_space: float = 75) -> Dict[str, np.ndarray]:
        """返回四种常用滤波结果：均值、高斯、中值、双边

        Args:
            kernel_size: 滤波核大小，自动修正为奇数，默认5
            sigmaX: 高斯滤波 X 方向标准差，0 则由 OpenCV 自动计算，默认0
            sigmaY: 高斯滤波 Y 方向标准差，None 时与 sigmaX 相同，默认None
            bilateral_d: 双边滤波的邻域直径，默认9
            sigma_color: 双边滤波的颜色空间标准差，默认75
            sigma_space: 双边滤波的坐标空间标准差，默认75
        """
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<统一核大小奇偶校验、参数校验、支持 sigmaY>
        if self.origin_img is None:
            raise RuntimeError("请先调用 load_image 加载图像")
        if kernel_size < 1:
            raise ValueError(f"kernel_size 必须 >= 1，当前值: {kernel_size}")
        if bilateral_d < 1:
            raise ValueError(f"bilateral_d 必须 >= 1，当前值: {bilateral_d}")

        ksize = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
        if ksize != kernel_size:
            print(f"[提示] kernel_size 已自动调整为奇数: {ksize}")

        ksize_tuple = (ksize, ksize)
        sigma_y = sigmaX if sigmaY is None else sigmaY
        src = self.origin_img

        blur_mean = cv2.blur(src, ksize_tuple)
        blur_gauss = cv2.GaussianBlur(src, ksize_tuple, sigmaX=sigmaX, sigmaY=sigma_y)
        blur_med = cv2.medianBlur(src, ksize)
        blur_bilateral = cv2.bilateralFilter(
            src, d=bilateral_d,
            sigmaColor=sigma_color, sigmaSpace=sigma_space
        )
        return {
            "均值滤波": blur_mean,
            "高斯滤波": blur_gauss,
            "中值滤波": blur_med,
            "双边滤波(保边)": blur_bilateral
        }
        # AI-END

    # ===================== 边缘检测模块 =====================
    def edge_detect(self, canny_thresh1: int = 50, canny_thresh2: int = 150,
                      sobel_ksize: int = 3, lap_ksize: int = 3,
                      canny_blur: bool = True, canny_blur_ksize: int = 5,
                      l2gradient: bool = False) -> Dict[str, np.ndarray]:
        """Canny、Sobel X/Y、Laplacian边缘检测

        Args:
            canny_thresh1: Canny 低阈值，默认50
            canny_thresh2: Canny 高阈值，默认150
            sobel_ksize: Sobel 核大小，自动修正为奇数，默认3
            lap_ksize: Laplacian 核大小，自动修正为奇数，默认3
            canny_blur: Canny 前是否高斯平滑降噪，默认True
            canny_blur_ksize: Canny 前置平滑核大小，默认5
            l2gradient: Canny 是否使用 L2 梯度范数，默认False
        """
        # AI-BEGIN: 2026-06-11 13:59, Composer
        # 说明：<参数校验、Canny 前置降噪、Sobel 梯度幅值融合、核大小奇偶修正>
        if self.gray_img is None:
            raise RuntimeError("请先调用 load_image 加载图像")
        if canny_thresh1 < 0 or canny_thresh2 < 0:
            raise ValueError("Canny 阈值不能为负数")
        if canny_thresh1 > canny_thresh2:
            canny_thresh1, canny_thresh2 = canny_thresh2, canny_thresh1
            print(f"[提示] Canny 阈值已自动交换: {canny_thresh1} / {canny_thresh2}")

        sobel_k = sobel_ksize if sobel_ksize % 2 == 1 else sobel_ksize + 1
        lap_k = lap_ksize if lap_ksize % 2 == 1 else lap_ksize + 1
        if sobel_k != sobel_ksize:
            print(f"[提示] sobel_ksize 已自动调整为奇数: {sobel_k}")
        if lap_k != lap_ksize:
            print(f"[提示] lap_ksize 已自动调整为奇数: {lap_k}")

        gray = self.gray_img
        canny_src = gray
        if canny_blur:
            blur_k = canny_blur_ksize if canny_blur_ksize % 2 == 1 else canny_blur_ksize + 1
            canny_src = cv2.GaussianBlur(gray, (blur_k, blur_k), 0)

        canny = cv2.Canny(
            canny_src, threshold1=canny_thresh1, threshold2=canny_thresh2,
            apertureSize=3, L2gradient=l2gradient
        )

        sobel_x64 = cv2.Sobel(gray, cv2.CV_64F, dx=1, dy=0, ksize=sobel_k)
        sobel_y64 = cv2.Sobel(gray, cv2.CV_64F, dx=0, dy=1, ksize=sobel_k)
        sobel_x = cv2.convertScaleAbs(sobel_x64)
        sobel_y = cv2.convertScaleAbs(sobel_y64)
        sobel_merge = cv2.convertScaleAbs(cv2.magnitude(sobel_x64, sobel_y64))

        laplacian = cv2.convertScaleAbs(cv2.Laplacian(gray, cv2.CV_64F, ksize=lap_k))
        return {
            "Canny边缘": canny,
            "Sobel X": sobel_x,
            "Sobel Y": sobel_y,
            "Sobel融合": sobel_merge,
            "Laplacian": laplacian
        }
        # AI-END

    # ===================== 形态学运算（腐蚀/膨胀/开/闭） =====================
    def morphology_ops(self, kernel_size: int = 5, iter_times: int = 1,
                        kernel_shape: int = cv2.MORPH_RECT,
                        border_type: int = cv2.BORDER_CONSTANT) -> Dict[str, np.ndarray]:
        """腐蚀、膨胀、开/闭运算及形态学梯度

        Args:
            kernel_size: 结构元素大小，自动修正为奇数，默认5
            iter_times: 迭代次数，作用于全部形态学操作，默认1
            kernel_shape: 结构元素形状，矩形/椭圆/十字，默认 cv2.MORPH_RECT
            border_type: 边界处理方式，默认 cv2.BORDER_CONSTANT
        """
        # AI-BEGIN: 2026-06-11 14:06, Composer
        # 说明：<参数校验、奇数核修正、开闭梯度支持迭代、统一边界处理>
        if self.gray_img is None:
            raise RuntimeError("请先调用 load_image 加载图像")
        if kernel_size < 1:
            raise ValueError(f"kernel_size 必须 >= 1，当前值: {kernel_size}")
        if iter_times < 1:
            raise ValueError(f"iter_times 必须 >= 1，当前值: {iter_times}")

        valid_shapes = (cv2.MORPH_RECT, cv2.MORPH_ELLIPSE, cv2.MORPH_CROSS)
        if kernel_shape not in valid_shapes:
            raise ValueError(
                f"kernel_shape 必须为 MORPH_RECT / MORPH_ELLIPSE / MORPH_CROSS，当前值: {kernel_shape}"
            )

        ksize = kernel_size if kernel_size % 2 == 1 else kernel_size + 1
        if ksize != kernel_size:
            print(f"[提示] kernel_size 已自动调整为奇数: {ksize}")

        gray = self.gray_img
        kernel = cv2.getStructuringElement(kernel_shape, (ksize, ksize))

        erode = cv2.erode(gray, kernel, iterations=iter_times, borderType=border_type)
        dilate = cv2.dilate(gray, kernel, iterations=iter_times, borderType=border_type)

        open_op, close_op, gradient = gray, gray, gray
        for _ in range(iter_times):
            open_op = cv2.morphologyEx(open_op, cv2.MORPH_OPEN, kernel, borderType=border_type)
            close_op = cv2.morphologyEx(close_op, cv2.MORPH_CLOSE, kernel, borderType=border_type)
            gradient = cv2.morphologyEx(gradient, cv2.MORPH_GRADIENT, kernel, borderType=border_type)

        return {
            "腐蚀": erode,
            "膨胀": dilate,
            "开运算": open_op,
            "闭运算": close_op,
            "形态梯度": gradient
        }
        # AI-END

    # ===================== 几何变换：缩放、旋转、平移、翻转 =====================
    def resize_img(self, new_w: int, new_h: int,
                    interpolation: int = cv2.INTER_CUBIC) -> np.ndarray:
        """图像缩放"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 interpolation 参数，支持多种插值方式>
        resize_img = cv2.resize(self.origin_img, (new_w, new_h), interpolation=interpolation)
        return resize_img
        # AI-END

    def rotate_img(self, angle: float, scale: float = 1.0,
                    center: Tuple[int, int] = None,
                    border_mode: int = cv2.BORDER_CONSTANT,
                    border_value: Tuple[int, int, int] = (0, 0, 0),
                    interpolation: int = cv2.INTER_LINEAR) -> np.ndarray:
        """图像旋转，自动保留完整画面

        Args:
            angle: 旋转角度（度），正数逆时针
            scale: 缩放比例，默认1.0
            center: 旋转中心 (x, y)，默认图像中心
            border_mode: 边界填充模式，默认 cv2.BORDER_CONSTANT
            border_value: 边界填充颜色 (B,G,R)，默认黑色 (0,0,0)，仅 BORDER_CONSTANT 生效
            interpolation: 插值方式，默认 cv2.INTER_LINEAR
        """
        # AI-BEGIN: 2026-06-11 14:45, Qoder
        # 说明：<新增快速路径、边界填充、插值方式、自定义旋转中心等参数>
        # 快速路径：90/180/270 度整数旋转，使用 cv2.rotate 加速
        if scale == 1.0 and angle in (90, -270, 180, -180, 270, -90):
            norm_angle = angle % 360
            rotate_code = {90: cv2.ROTATE_90_CLOCKWISE,
                           180: cv2.ROTATE_180,
                           270: cv2.ROTATE_90_COUNTERCLOCKWISE}
            if norm_angle in rotate_code:
                return cv2.rotate(self.origin_img, rotate_code[norm_angle])

        # 旋转中心
        cx, cy = (self.w // 2, self.h // 2) if center is None else center
        rot_mat = cv2.getRotationMatrix2D((cx, cy), angle, scale)

        # 计算旋转后画布大小
        cos_val = np.abs(rot_mat[0, 0])
        sin_val = np.abs(rot_mat[0, 1])
        new_w = int(self.h * sin_val + self.w * cos_val)
        new_h = int(self.h * cos_val + self.w * sin_val)

        # 平移补偿，使旋转后图像居中
        rot_mat[0, 2] += (new_w / 2) - cx
        rot_mat[1, 2] += (new_h / 2) - cy

        rotate_out = cv2.warpAffine(
            self.origin_img, rot_mat, (new_w, new_h),
            flags=interpolation,
            borderMode=border_mode,
            borderValue=border_value
        )
        return rotate_out
        # AI-END

    def flip_img(self, flip_code: int) -> np.ndarray:
        """翻转 0上下 1左右 -1对角"""
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 flip_code 校验，只允许 0/1/-1>
        if flip_code not in (0, 1, -1):
            raise ValueError(
                f"flip_code 必须为 0(上下)、1(左右) 或 -1(对角)，当前值: {flip_code}"
            )
        return cv2.flip(self.origin_img, flip_code)
        # AI-END

    def translate_img(self, dx: int, dy: int) -> np.ndarray:
        """平移 dx右移 dy下移"""
        trans_mat = np.float32([[1, 0, dx], [0, 1, dy]])
        trans_out = cv2.warpAffine(self.origin_img, trans_mat, (self.w, self.h))
        return trans_out

    # ===================== 图像融合与ROI截取 =====================
    def roi_crop(self, x1: int, y1: int, x2: int, y2: int) -> np.ndarray:
        """截取ROI感兴趣区域"""
        if x1 < 0 or y1 < 0 or x2 > self.w or y2 > self.h:
            print("[警告] ROI超出图像边界，自动裁剪到合法范围")
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(self.w, x2), min(self.h, y2)
        roi = self.origin_img[y1:y2, x1:x2]
        return roi

    def mix_img(self, img2: np.ndarray, alpha: float = 0.5) -> np.ndarray:
        """两张同尺寸图像线性融合 alpha:原图权重"""
        if img2.shape != self.origin_img.shape:
            img2 = cv2.resize(img2, (self.w, self.h))
        mix_out = cv2.addWeighted(self.origin_img, alpha, img2, 1 - alpha, 0)
        return mix_out

    # ===================== 绘图工具：矩形、圆、文字、线段 =====================
    def draw_on_img(self, copy_img: np.ndarray) -> np.ndarray:
        draw = copy_img.copy()
        # 矩形
        cv2.rectangle(draw, (50, 50), (200, 200), (0, 0, 255), thickness=2)
        # 圆形
        cv2.circle(draw, (self.w // 2, self.h // 2), 80, (0, 255, 0), thickness=-1)
        # 直线
        cv2.line(draw, (0, 0), (self.w, self.h), (255, 0, 0), thickness=3)
        # 文字
        cv2.putText(draw, "Image Process Demo", (30, self.h - 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2)
        return draw

    # ===================== 批量处理文件夹图像 =====================
    @staticmethod
    def batch_process(folder_path: str, target_w: int = 640, target_h: int = 480,
                      output_dir: str = "./batch_out"):
        """批量缩放所有图片并保存

        Args:
            folder_path: 输入图片文件夹路径
            target_w: 目标宽度，默认640
            target_h: 目标高度，默认480
            output_dir: 输出目录，默认./batch_out
        """
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<新增 output_dir 参数，去掉输出目录硬编码>
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        file_list = os.listdir(folder_path)
        proc = ImageProcessor()
        for fname in file_list:
            if fname.lower().endswith(SUPPORT_SUFFIX):
                full_path = os.path.join(folder_path, fname)
                if not proc.load_image(full_path):
                    continue
                resized = proc.resize_img(target_w, target_h)
                save_path = os.path.join(output_dir, fname)
                cv2.imwrite(save_path, resized)
        print(f"[批量完成] 输出目录: {output_dir}")
        # AI-END

    # ===================== 基础图像分割（阈值分割演示） =====================
    def simple_segment(self, thresh: int = 100, min_area: int = 100,
                        morph_open: int = 0, morph_close: int = 0) -> np.ndarray:
        """基于二值化+轮廓提取简单前景分割

        Args:
            thresh: 二值化阈值，默认100
            min_area: 最小轮廓面积，小于此值的噪点会被过滤，默认100
            morph_open: 开运算核大小（去白噪点），0表示不做，默认0
            morph_close: 闭运算核大小（填黑洞），0表示不做，默认0
        """
        # AI-BEGIN: 2026-06-11, AI
        # 说明：<改进 simple_segment，增加阈值参数、形态学操作和面积过滤>
        bin_img = self.binarize(thresh=thresh)

        # 形态学处理：开运算去噪 / 闭运算填洞
        if morph_open > 0:
            kernel_open = np.ones((morph_open, morph_open), np.uint8)
            bin_img = cv2.morphologyEx(bin_img, cv2.MORPH_OPEN, kernel_open)
        if morph_close > 0:
            kernel_close = np.ones((morph_close, morph_close), np.uint8)
            bin_img = cv2.morphologyEx(bin_img, cv2.MORPH_CLOSE, kernel_close)

        contours, _ = cv2.findContours(bin_img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # 过滤面积小于 min_area 的小噪点轮廓
        valid_contours = [cnt for cnt in contours if cv2.contourArea(cnt) >= min_area]

        mask = np.zeros_like(self.gray_img)
        cv2.drawContours(mask, valid_contours, -1, 255, -1)
        seg_result = cv2.bitwise_and(self.origin_img, self.origin_img, mask=mask)
        return seg_result
        # AI-END


# ===================== 主程序演示入口 =====================
def main():
    print("===== Python OpenCV 图像处理工具箱启动 =====")
    # 实例化处理器
    processor = ImageProcessor()

    # 1. 加载图片（替换为你的图片路径）
    test_img_path = "test.jpg"
    if not processor.load_image(test_img_path):
        print("未找到test.jpg，程序退出，请修改图片路径后重试！")
        return

    # 2. 灰度与二值化演示
    gray = processor.get_gray()
    bin_fixed = processor.binarize(120)
    bin_adapt = processor.adaptive_binarize(block_size=21)
    processor.show_compare(
        [processor.origin_img, gray, bin_fixed, bin_adapt],
        ["原图BGR", "灰度图", "固定阈值二值", "自适应二值"]
    )
    processor.save_img(gray, "01_gray")
    processor.save_img(bin_fixed, "02_bin_fixed")
    processor.save_img(bin_adapt, "03_bin_adapt")

    # 3. 滤波降噪展示
    blur_dict = processor.blur_all(kernel_size=7)
    blur_imgs = list(blur_dict.values())
    blur_titles = list(blur_dict.keys())
    processor.show_compare(blur_imgs, blur_titles, row=2)
    for name, img in blur_dict.items():
        processor.save_img(img, f"04_{name}")

    # 4. 边缘检测
    edge_dict = processor.edge_detect()
    edge_imgs = list(edge_dict.values())
    edge_titles = list(edge_dict.keys())
    processor.show_compare(edge_imgs, edge_titles, row=2)
    for name, img in edge_dict.items():
        processor.save_img(img, f"05_{name}")

    # 5. 形态学操作
    morph_dict = processor.morphology_ops(kernel_size=4)
    morph_imgs = list(morph_dict.values())
    morph_titles = list(morph_dict.keys())
    processor.show_compare(morph_imgs, morph_titles, row=2)
    for name, img in morph_dict.items():
        processor.save_img(img, f"06_{name}")

    # 6. 几何变换演示
    resize_640 = processor.resize_img(640, 480)
    rotate_30 = processor.rotate_img(30, scale=0.9)
    flip_lr = processor.flip_img(1)
    trans_50 = processor.translate_img(50, 30)
    processor.show_compare(
        [resize_640, rotate_30, flip_lr, trans_50],
        ["缩放640×480", "旋转30度", "左右翻转", "平移(50,30)"]
    )
    processor.save_img(resize_640, "07_resize")
    processor.save_img(rotate_30, "08_rotate30")
    processor.save_img(flip_lr, "09_flip_lr")
    processor.save_img(trans_50, "10_translate")

    # 7. Gamma校正、直方图均衡
    gamma_04 = processor.gamma_correct(gamma=0.4)
    eq_gray, clahe_gray = processor.hist_equalize()
    processor.show_compare(
        [processor.origin_img, gamma_04, eq_gray, clahe_gray],
        ["原图", "Gamma=0.4提亮", "全局均衡", "CLAHE自适应均衡"]
    )
    processor.save_img(gamma_04, "11_gamma04")
    processor.save_img(eq_gray, "12_hist_eq")
    processor.save_img(clahe_gray, "13_clahe")

    # 8. 绘图、ROI分割、简单分割
    draw_img = processor.draw_on_img(processor.origin_img)
    roi_area = processor.roi_crop(100, 100, 350, 350)
    seg_img = processor.simple_segment()
    processor.show_compare(
        [draw_img, roi_area, seg_img],
        ["绘图标记图", "ROI截取区域", "轮廓分割前景"]
    )
    processor.save_img(draw_img, "14_draw_mark")
    processor.save_img(roi_area, "15_roi_crop")
    processor.save_img(seg_img, "16_simple_segment")

    print("\n===== 全部图像处理完成，结果保存在 ./output_img 文件夹 =====")
    print("额外功能调用示例：")
    print("1. 批量处理文件夹：ImageProcessor.batch_process('./img_folder', 640, 480)")
    print("2. 图像融合：processor.mix_img(另一张图数组, alpha=0.6)")


if __name__ == "__main__":
    main()