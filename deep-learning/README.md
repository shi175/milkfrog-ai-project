# 深度学习课程实验（实验一～四）

内蒙古大学 电子信息工程学院 · 通信工程（产教融合培养）· 石骐瑞 · 0241123148

四次实验按“PyTorch 基础 → 线性/逻辑回归 → 全连接与卷积网络 → 循环网络与文本生成”递进，报告与代码一一对应：
`reports/` 下是四份正式报告（A4、统一模板，共 45 页），`code/` 下是四个实验的可运行脚本。

## 实验与结果一览

| 实验 | 主题 | 报告 | 代码 | 主要结果 |
|---|---|---|---|---|
| 实验一 | PyTorch 基础与梯度下降：手写梯度与 autograd 对比，学习率 0.01 / 0.1 / 0.5 | [8 页](reports/实验01_PyTorch基础与梯度下降比较.pdf) | [code/实验01](code/实验01_PyTorch基础与梯度下降/) | 学习率 0.1 时两种实现结果一致；0.5 出现震荡不收敛 |
| 实验二 | 多元线性回归与二分类逻辑回归：学习率、批大小的影响 | [13 页](reports/实验02_多元线性回归与逻辑回归.pdf) | [code/实验02](code/实验02_多元线性回归与逻辑回归/) | 真实权重测试准确率 0.920；OLS 验证损失 0.03756，与理论最优 0.03744 接近 |
| 实验三 | 全连接与卷积神经网络：鸢尾花（hidden 16/32）、MNIST、CIFAR-10 | [13 页](reports/实验03_全连接网络与卷积神经网络分类.pdf) | [code/实验03](code/实验03_全连接网络与卷积网络分类/) | 鸢尾花 0.900；MNIST 0.950（5 轮、5000 样本）；CIFAR-10 0.480 |
| 实验四 | RNN 与 LSTM 字符级文本生成：循环单元与序列长度对比 | [11 页](reports/实验04_RNN与LSTM字符级文本生成.pdf) | [code/实验04](code/实验04_RNN与LSTM字符级文本生成/) | 测试困惑度 RNN(24) 1.37、LSTM(24) 1.55、LSTM(48) 3.34 |

## 运行环境

| 依赖 | 版本 |
|---|---|
| Python | 3.10.11 |
| PyTorch | 2.6.0（CPU） |
| torchvision | 0.21.0 |
| numpy / matplotlib / scikit-learn | 2.2.6 / 3.10.9 / 1.7.2 |

## 运行方法

在对应实验的代码目录下执行（每次运行换一个 `--out`，否则会提示目录已有结果）：

```bash
# 实验一
python lab1.py --lr 0.01 --out outputs/l1_lr001
python lab1.py --lr 0.1  --out outputs/l1_lr01
python lab1.py --lr 0.5  --out outputs/l1_lr05

# 实验二
python lab2.py --task regression --out outputs/l2_reg_base
python lab2.py --task regression --lr 0.1 --out outputs/l2_reg_lr
python lab2.py --task regression --batch-size 128 --out outputs/l2_reg_batch
python lab2.py --task binary --out outputs/l2_bin_base
python lab2.py --task binary --lr 0.1 --out outputs/l2_bin_lr
python lab2.py --task binary --batch-size 128 --out outputs/l2_bin_batch

# 实验三
python lab3.py --dataset iris --epochs 100 --out outputs/l3_iris16
python lab3.py --dataset iris --epochs 100 --hidden 32 --out outputs/l3_iris32
python lab3.py --dataset mnist --download --out outputs/l3_mnist
python lab3.py --dataset cifar10 --download --out outputs/l3_cifar

# 实验四
python lab4.py --model rnn  --out outputs/l4_rnn24
python lab4.py --model lstm --out outputs/l4_lstm24
python lab4.py --model lstm --seq-len 48 --out outputs/l4_lstm48
```

调试可用 `--smoke`：小规模、不下载数据、轮数极少，正式结果不包含 `--smoke` 的运行。

## 约定

- `lab_utils.py` 为课程提供的共用工具，四个实验各放一份、内容一致，未做修改。
- 全部编号 TODO（L1-01～L1-08、L2-01～L2-08、L3-01～L3-09、L4-01～L4-10）均已补全，编号注释保留。
- 数据集（MNIST、CIFAR-10）、模型权重（`best.pt`）与运行输出不进入仓库；实验三首次运行需 `--download` 联网下载到 `./data`。
- 报告由本人正式运行结果整理，含 PyCharm 界面截图、代码清单与逐段分析、混淆矩阵与逐类准确率。
