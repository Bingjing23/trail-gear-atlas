# Trail Gear Atlas

> **在线访问 / Live Site**: https://bingjing23.github.io/trail-gear-atlas/

**Trail Gear Atlas** 是一款面向 **轻量化徒步（Ultralight Hiking）与阿式攀登（Alpine Climbing）** 玩家的极简装备管理与多路线负重规划静态网页应用。无需后端服务器或账号登录，所有数据保存在本地浏览器与你的个人 `.csv` 表格中。

---

## 一、核心亮点

1. **5,894 件 UL + 阿攀专业装备库（`dist/catalog.json`）**
   - 收录来自 **K2 Base Camp**（含 867 件冰镐/冰爪/安全带/头盔等阿攀装备）、**Backpacking Light Australia**、**Ultralight Gear**、**Wild Earth** 与 **Paddy Pallin** 的真实商品数据（含克重、AUD 价格、官方链接与 5,849 张高清图片）。
2. **本地 CSV 路径绑定与双向同步**
   - 首次通过 **`📂 导入 / 绑定本地 CSV`** 或 **`💾 新建并绑定 CSV`** 选定本地 `.csv` 文件后，浏览器通过 File System Access API + IndexedDB 记住文件句柄；
   - 在网页内修改装备、增减打包数量、切换穿戴（Worn）或分摊（Shared）状态后，点击 **`🔄 更新表格`** 即可直接写回原 `.csv` 文件（同时保存所有路线的 `Trail Packs` 状态与图片链接）。
3. **极简初始体验**
   - 新访客首次打开仅加载 **1 顶帐篷 + 1 个背包** 2 件示例装备，不会被海量数据淹没，可随时清空或新建属于自己的 CSV。
4. **多路线打包与负重光谱分析**
   - 内置 **Milford Track**、**Overland Track**、**Tongariro Northern Circuit** 等路线模板并支持自定义新路线；
   - 自动计算 **背负总重（Carried Load）**、**基准净重（Base Weight）**、**随身穿戴（Worn）** 与 **全身行头总重（Skin-out）**，顶部提供 6 大系统占比 **负重结构光谱条**；
   - 在任意装备详情弹窗中，可通过 **多路线胶囊（Trail Pack Pills）** 直接为不同路线一键打包或调整数量。
5. **心愿单测重与双装备对比**
   - 支持把心愿单装备临时放入路线测算减重效果；点击任意两张卡片右上角的 **`⚖️`** 即可弹出悬浮对比条，直观查看克重差与价差。
6. **中英文严格隔离 & 公英制切换**
   - 支持纯中文 / 纯英文一键切换，以及 `g / kg` 与 `oz / lb` 实时换算。

---

## 二、快速上手（用户手册）

### 1. 新用户如何开始
1. 打开 https://bingjing23.github.io/trail-gear-atlas/，你会看到 2 件示例装备（1 顶帐篷 + 1 个背包）。
2. 点击顶部 CSV 同步栏的 **`💾 新建并绑定 CSV`**，在本地电脑选择一个保存位置创建自己的装备表格（或在右上角头像菜单中先清空示例装备）。
3. 点击工具栏 **`+ 添加装备`**：
   - **方案 A（推荐）**：直接搜索 5,894 件库内的品牌/型号一键填入；
   - **方案 B**：粘贴商品网址自动抓取名称与图片；
   - **手动录入**：填写名称后，若图片留空，保存时也会自动尝试从内置图库匹配图片，或上传本地实拍照片（自动压缩为轻量 WebP）。
   - 勾选底部的 **“保存并直接加入当前路线背包”** 可一步完成录入与入包。

### 2. 日常修改与保存回本地 CSV
- **修改后写回表格**：在网页中修改任何装备属性或更改背包打包数量后，顶部会出现 **`🔄 更新表格`**，点击即可直接覆盖写回绑定的 `.csv` 文件。
- **重启浏览器后读取最新**：由于浏览器安全策略，重启浏览器后首次访问请点击同步栏的 **`↻ 读取最新`** 重新授权读取本地 CSV（无需重新找文件夹）。

### 3. 给同一件装备打包到多条路线
- **单路线快捷操作**：直接在首页卡片底部点击 **`+ 加入 [当前路线]`**。
- **跨路线打包**：点击装备卡片打开详情弹窗，在左侧 **路线打包** 卡片内点击任意路线胶囊（如 `Overland Track`、`Tongariro`），即可直接在该弹窗内完成多路线打包与数量调整。

### 4. 四大装备状态
- **已拥有 / 现役**：手头已有、可随时打包的装备（导入旧表时 `使用中 / 已购入 / 礼品 / 旧款` 会自动兼容归入此类）。
- **✨ 想买心愿**：计划购入的装备，可在心愿单标签页单独管理并试装测重。
- **已丢失**：保留历史记录，不计入现役可用筛选。
- **已闲置 / 出掉**：准备转手、已退货或退役的装备。

---

## 三、项目结构与本地开发

```text
gear-site/
├── dist/
│   ├── index.html                  # 主页面结构与弹窗模板
│   ├── styles.css                  # 极简风格样式与响应式布局
│   ├── app.js                      # 核心状态管理、CSV 同步、图表与多语言引擎
│   ├── favicon.svg                 # Trail Gear Atlas 山野徽章 Logo
│   ├── gear.json                   # 基础参考装备数据
│   ├── catalog.json                # 5,894 件 UL + 阿攀可搜索装备库
│   ├── my-owned-gear-baseline.csv  # 示例基准 CSV
│   └── images/                     # 本地 WebP 装备实拍/官方图片
├── scripts/
│   ├── expand_catalog_3000.py      # 从 Ultralight Gear 与 K2 拉取徒步装备
│   ├── add_wildearth_catalog.py    # 从 Wild Earth 补充装备
│   └── add_bpl_and_alpine.py       # 从 Backpacking Light AU 与 K2 补充 UL 与阿攀装备
└── test_app_logic.mjs              # 无头 Chrome 端到端自动化测试（40 项）
```

### 本地预览与测试
```bash
# 1. 本地静态预览
python3 -m http.server 8765 --directory dist

# 2. 运行语法检查与 40 项端到端自动化测试
node -c dist/app.js && node test_app_logic.mjs
```

---

## English Overview

**Trail Gear Atlas** is a zero-backend, minimalist gear inventory and multi-trail pack planner built for **Ultralight Hiking** and **Alpine Climbing**:
- **5,894-item Searchable Catalog**: Real specs, AUD prices, and photos from K2 Base Camp (including 867 alpine climbing items), Backpacking Light AU, Ultralight Gear, Wild Earth, and Paddy Pallin.
- **Persistent Local CSV Sync**: Link or create a local `.csv` file once (`FileSystemFileHandle` persisted in IndexedDB), edit gear or pack quantities in the browser, and click **Update CSV** to write directly back to the same file on disk (including multi-trail `Trail Packs` and `Image` columns).
- **Multi-Trail Pack Planning**: Switch between trails via pills inside any item's detail modal, inspect the live **Pack Weight Spectrum Bar**, compare any two items side-by-side (`⚖️`), and toggle **EN / 中文** or **g / oz** seamlessly.
