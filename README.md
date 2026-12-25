# Coffee Connection

手冲咖啡 App 原型（PWA，电脑和手机都能用）：

- **冲煮**：按上次参数快速记一杯，记录粉量、水温、研磨、评分
- **风味图**：冲煮和打卡都能给酸度、甜感、花香、茶感、苦度各打 0–5 分，画成五边形；冲煮记录点开后可以喝完再补（存在记录的 `fl` 里，不会发到动态）
- **豆仓**：录入咖啡豆（支持多产地拼配），按豆袋上的写法搜索产区（国家自动匹配），选烘焙商；看养豆、赏味期
- **地图**（都能拖动、双指 / 滚轮缩放）：
  - 产区地图：世界地图 → 点国家放大 → 大区 / 下属产区边界，喝过的自动点亮
  - 烘焙商地图：可缩放世界地图，按城市标记值得买的烘焙商（含 Roastful 2024 Top 100），可打卡；名单外的烘焙商可以自己标到地图上（会随账号同步）
  - 咖啡馆地图：World's 100 Best Coffee Shops，可打卡
- **咖啡馆打卡**：在「冲煮」页打卡，只有咖啡馆必填；可带评分、感想、照片（只存本机）、产区和烘焙商，三张地图依次播放点亮动画；可生成分享图和年度回顾
- **账号与同步**（可选）：邮箱注册登录，手机电脑同步。记录默认先存在本机，上传方式自己选：
  - **实时上传**：每次保存后自动上传
  - **攒着再传**（默认）：点「上传 N 条」时一起传
  - **不上传**：只存在这台设备
  - 私密的冲煮记录、示例数据永远不上传
- **好友和动态**（登录后可用）：用邀请码或链接加好友，对方同意才算；打卡、冲煮、入库时可选「发给好友」，默认仅自己；好友的动态按时间排列，可以点赞，自己的可以随时撤回。价格和照片不会发出去

纯静态网站，不需要构建。`config.js` 留空时是「本地模式」，不需要任何账号。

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

### 3. ★ 建 Supabase 数据库（开账号同步才需要）

1. 登录 https://supabase.com ，点 **New project**（建议单独建一个，别和球星卡共用：以后同学注册的账号不会混进去）。区域选 **Frankfurt（eu-central）**；以后主要给国内用，可考虑新加坡或东京。
2. 左侧 **SQL Editor → New query**，把 `supabase/schema.sql` 全部粘进去，点 **Run**，看到 *Success* 即可（可重复运行）。
   - 要用好友和动态：再新开一个查询，把 `supabase/friends.sql` 全部粘进去运行一次。没运行时，「动态」页会显示还没开通，其他功能不受影响。
3. 左侧 **Authentication → Sign In / Providers**：确认 Email 开启。
   - 自己和几个同学试用：可以关掉 **Confirm email**，注册后直接登录。
   - 开着的话：到 **Authentication → URL Configuration**，把 **Site URL** 改成 Vercel 网址，确认邮件里的链接才会跳回 App。
4. **Project Settings → API**（或 **Data API**），复制 **Project URL** 和 **anon public** key。
5. 把这两样填进仓库里的 `config.js`（在 GitHub 网页上点文件 → 铅笔图标编辑 → Commit），或者发给 Claude 帮你填。Vercel 会自动重新部署。

> anon key 本来就是给网页公开用的；数据安全靠 `schema.sql` 里的行级权限，每个账号只能读写自己的记录；好友只能看到 `friends.sql` 里那张动态表，看不到记录表。**不要**把 service_role key 放进 `config.js`。

### 4. 装到手机主屏幕

- **iPhone**：Safari 打开网址 → 底部「分享」→「添加到主屏幕」
- **安卓**：Chrome 打开 → 菜单 →「安装应用」或「添加到主屏幕」

装好后断网也能打开（页面和地图数据会缓存在手机上）。

---

## 以后改代码

改完推到 GitHub，Vercel 会自动重新部署：

```bash
git add -A && git commit -m "说明" && git push
```

每次发布新版本，把 `index.html` 里的 `APPV` 和 `version.json` 改成同一个新版本号，App 会在用户切回来时提示「有新版本，点这里更新」。

改了 `map.json` 后，把 `index.html` 里的 `MAPV` 加 1（地图由页面自己下载、缓存在 `cc-map`，下载失败会自动重试，并先用旧版地图）；改了图标或 `vendor/` 里的文件后，把 `sw.js` 里的 `cc-v3` 依次加 1。这样手机和浏览器才会换掉旧缓存。`index.html` 和 `config.js` 是联网优先，不用改版本号。

## 注意

- **国内访问**：`*.vercel.app` 在中国大陆经常打不开。国内同学可以先用离线单文件版；以后正式给国内用户，需要国内云 + 备案域名，或绑定自己的域名再看连通性。
- **数据在本机**：没登录、或选了「不上传」时，换浏览器或清缓存会丢数据。
- **同步规则**：每条记录（豆子、冲煮、打卡）单独同步；本机改过还没传的以本机为准，其余以云端为准。删除也会同步。
- **Supabase 免费版**：项目连续一周没有访问会自动暂停，数据不丢，后台点 **Restore** 即可。
- **国内访问 Supabase**：`*.supabase.co` 在国内也可能慢或不通；同步失败时 App 照常可用，记录留在本机，下次再传。
- **投影**：世界地图用墨卡托投影（`tools/to_mercator.py`），经线竖直；用户标的位置仍按最早的 Natural Earth 坐标存，页面读写时换算（`fromP` / `toP`），不要直接改存储格式。
- **地图**：烘焙商和咖啡馆地图里，中国画出 34 个省级行政区的闭合轮廓，国界和海岛按国内地图画法，由 `tools/china_provinces.py` 生成（数据来源写在脚本开头）；印度等其他有争议边界的国家不做高亮多边形。国内公开发布地图需审图号，本应用没有。改过 `map.json` 后跑一遍 `tools/compact_map.py` 可以压缩路径。

## 项目结构

```
index.html            整个 App（HTML + CSS + JS）
config.js             Supabase 地址和 anon key（留空 = 本地模式）
supabase/schema.sql   同步表结构 + 行级权限
supabase/friends.sql  好友、动态、点赞的表和权限（只新建表，不改同步表）
vendor/supabase.js    Supabase 官方浏览器版（2.120.1），只在配置了服务器时加载
map.json              地图数据（世界、各产国产区边界、可缩放世界地图）
sw.js                 Service Worker：离线缓存
manifest.webmanifest  PWA 信息（名字、图标、主题色）
icon*.png / icon.svg  图标
vercel.json           缓存头设置
PLAN.md               开发计划
```
