# 欧标檩条设计工具 &middot; Eurocode Purlin Design Tool

基于 **EN 1993-1-3:2006** 冷弯薄壁型钢檩条设计工具，中英文双语界面。

---

## 快速开始

### 方式一：双击启动（推荐）

双击 **`start.bat`**，等待命令行窗口提示 `You can now view your Streamlit app`，浏览器会自动弹出。

### 方式二：命令行启动

```bash
python -m streamlit run app.py --server.port 8501
```

打开浏览器访问 [http://localhost:8501](http://localhost:8501)

---

## 界面功能

| 区域 | 说明 |
|------|------|
| 侧边栏（左） | 选择截面类型、型号、钢材牌号、跨度、檩距、拉条布置 |
| 荷载参数 | 风荷载区/场地粗糙度/檐口高度、雪荷载区（内置 EN 1991 查表） |
| 语言切换 | 侧边栏顶部 **中文 / English** 按钮 |
| 验算结果 | 利用率柱状图、弯矩图、各验算项通过率 |
| 截面特性 | 毛截面和有效截面参数 |
| 详细计算书 | 展开查看完整的计算过程输出 |

---

## 如何发送给其他人

### 方法：直接复制文件夹

将整个 **`purlin_design_tool`** 文件夹复制到对方电脑，让对方：

1. 安装 Python 3.8 或更高版本
2. 双击 **`setup.bat`** 安装依赖（会自动安装 streamlit 和 plotly）
3. 双击 **`start.bat`** 启动程序
4. 浏览器打开 [http://localhost:8501](http://localhost:8501)

> 如果对方没有 Python，请先访问 [python.org](https://python.org) 下载安装。

---

## 技术栈

- **Python 3.8+**
- **Streamlit** &mdash; Web 交互界面
- **Plotly** &mdash; 图表可视化
- **EN 1993-1-3:2006** &mdash; 核心设计规范

## 项目结构

```
purlin_design_tool/
  app.py                 &lt;-- Streamlit 主界面
  start.bat              &lt;-- 一键启动
  setup.bat              &lt;-- 一键安装依赖
  requirements.txt       &lt;-- Python 依赖清单
  README.md              &lt;-- 本说明文档
  purlin_design/         &lt;-- 计算核心包
    __init__.py
    models.py            &lt;-- 数据模型
    materials.py         &lt;-- 材料特性（S235~S460）
    sections.py          &lt;-- 截面特性（C型、Z型）
    loads.py             &lt;-- 荷载计算（EN 1991 风/雪）
    design.py            &lt;-- 设计验算（EN 1993-1-3）
    i18n.py              &lt;-- 中英文翻译
```

---

## 验算内容

| # | 验算项 | 规范依据 |
|---|--------|----------|
| 1 | 抗弯承载力（强度） | EN 1993-1-3 6.1.4 |
| 2 | 侧向扭转屈曲（LTB，风吸力） | EN 1993-1-3 6.2 |
| 3 | 抗剪承载力 | EN 1993-1-3 6.1.5 |
| 4 | 弯剪组合 | EN 1993-1-3 6.1.6 |
| 5 | 挠度验算（SLS） | EN 1993-1-3 7.2 |

荷载组合依据 **EN 1990 Eq 6.10**。

---

*Purlin Design Tool v0.1.0*
