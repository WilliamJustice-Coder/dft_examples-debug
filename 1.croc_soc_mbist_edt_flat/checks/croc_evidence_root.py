"""第二轮 Croc 外部证据定位。显式指定的路径无效时绝不回退到其他版次。"""
from pathlib import Path
import os

REG_REL = Path("xiazai/dft_examples_pr/Croc_第二轮_20261217/regression_2018")


def package_root(explicit=None):
    configured = explicit or os.environ.get("CROC_PKG_ROOT")
    base = Path(__file__).resolve().parents[3]
    choices = [Path(configured)] if configured else [base, base / "Croc_DFT"]
    for candidate in choices:
        if (candidate / REG_REL).is_dir():
            return candidate.resolve()
    raise FileNotFoundError(
        f"缺少 Croc 第二轮外部证据 {REG_REL}。请设置 CROC_PKG_ROOT 或 --pkg-root 指向 Croc_DFT。"
    )
