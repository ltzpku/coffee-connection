# Coffee Connection

手冲咖啡 App 原型（PWA，电脑和手机都能用）：

- **冲煮**：按上次参数快速记一杯，记录粉量、水温、研磨、评分
- **豆仓**：录入咖啡豆（支持多产地拼配），按豆袋上的写法搜索产区，选烘焙商；看养豆、赏味期
- **地图**：
  - 产区地图：世界地图 → 国家 → 大区 / 下属产区边界，喝过的自动点亮
  - 烘焙商地图：可缩放世界地图，按城市标记值得买的烘焙商（含 Roastful 2024 Top 100），可打卡
  - 咖啡馆地图：World's 100 Best Coffee Shops，可打卡
- **数据**：全部存在本机浏览器里（local-first），可导出

纯静态网站，不需要构建，没有后端。

---

## 一、本地试用

```bash
python3 -m http.server 8000
```

打开 http://localhost:8000 。（直接双击 `index.html` 也能用，但地图数据 `map.json` 需要通过网址加载。）

---

## 二、上线（Vercel）

带 ★ 的步骤需要你自己在网页上操作。

### 1. 代码已在 GitHub

仓库：https://github.com/ltzpku/coffee-connection

### 2. ★ 用 Vercel 部署

1. 用 GitHub 账号登录 https://vercel.com ，点 **Add New → Project**。
2. 列表里找到 `coffee-connection`，点 **Import**。
   - 如果列表里没有：点 **Adjust GitHub App Permissions**，在 GitHub 页面把 `coffee-connection` 加进允许的仓库。
3. **Framework Preset** 选 **Other**；Build Command、Output Directory 都留空。不需要环境变量。
4. 点 **Deploy**，几十秒后得到网址，如 `https://coffee-connection-xxx.vercel.app`。

### 3. 装到手机主屏幕

- **iPhone**：Safari 打开网址 → 底部「分享」→「添加到主屏幕」
- **安卓**：Chrome 打开 → 菜单 →「安装应用」或「添加到主屏幕」

装好后断网也能打开（页面和地图数据会缓存在手机上）。

---

## 以后改代码

改完推到 GitHub，Vercel 会自动重新部署：

```bash
git add -A && git commit -m "说明" && git push
```

改了 `index.html` 或 `map.json` 后，把 `sw.js` 第一行的 `cc-v1` 改成 `cc-v2`（依次递增），手机上才会换掉旧缓存。

## 注意

- **国内访问**：`*.vercel.app` 在中国大陆经常打不开。国内同学可以先用离线单文件版；以后正式给国内用户，需要国内云 + 备案域名，或绑定自己的域名再看连通性。
- **数据在本机**：现在没有账号和同步，换浏览器或清缓存会丢数据，记得用「数据」导出备份。
- **地图**：中国、印度等有争议边界的国家不做高亮多边形（国内发布地图需审图号）。

## 项目结构

```
index.html            整个 App（HTML + CSS + JS）
map.json              地图数据（世界、各产国产区边界、可缩放世界地图）
sw.js                 Service Worker：离线缓存
manifest.webmanifest  PWA 信息（名字、图标、主题色）
icon*.png / icon.svg  图标
vercel.json           缓存头设置
PLAN.md               开发计划
```
