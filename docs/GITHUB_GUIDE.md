# 从零发布到 GitHub（新手专用）

这份指南只针对当前这个项目。你已经有的文件我都处理好了，你只需要按顺序做 4 件事。

---

## 先理解 4 个词（30 秒）

| 词 | 大白话 |
|---|---|
| 仓库 repository | GitHub 上放这个项目的文件夹 |
| 提交 commit | 给当前文件状态拍一张快照，并写一句说明 |
| 远程 remote | 本地仓库和 GitHub 仓库之间的连接地址 |
| 推送 push | 把本地快照上传到 GitHub |

流程永远是：**改文件 → add → commit → push**。

---

## 当前进度

我已在你的机器上完成：

```bash
cd /Volumes/团队文件-Agent共通/sap-invoice-audit-copilot
git init -b main
git add .
```

23 个文件已暂存，`.venv`、`__pycache__`、`.env` 已被 `.gitignore` 排除，不会上传。

还差：**配置提交身份 → commit → 在 GitHub 建仓库 → push**。

---

## 第 1 步：配置提交身份

把下面两条命令里的 `<你的GitHub用户名>` 和 `<你的邮箱>` 换成你自己的，然后执行。

```bash
git config user.name "<你的GitHub用户名>"
git config user.email "<你的邮箱>"
```

邮箱建议用 GitHub 提供的 noreply 邮箱，格式是：

```
<数字ID>+<用户名>@users.noreply.github.com
```

在 GitHub → Settings → Emails 里能看到。如果不想找，直接用你注册 GitHub 的邮箱也可以。

---

## 第 2 步：提交快照

```bash
git commit -m "Initial ERP AI invoice audit copilot"
```

成功后会看到一串类似 `8f3a2c1` 的编号，这就是你的提交记录。

**可选检查**：
```bash
git log --oneline
```

---

## 第 3 步：在 GitHub 网页上创建仓库

1. 打开 <https://github.com/new>（登录后）。
2. Repository name 填：`sap-invoice-audit-copilot`
3. Description 可填：`ERP AI portfolio: invoice three-way match audit copilot`
4. 选 **Public**（Streamlit Cloud 免费部署需要公开仓库；如果介意，后面可改私有并升级部署方案）。
5. **不要**勾选 “Add a README file”、”Add .gitignore”、”Choose a license”——本地已经有这些文件，勾了会冲突。
6. 点 **Create repository**。

创建完会看到一个页面，上面有一串以 `git remote add origin ...` 开头的地址。不用复制它，用下面我给你的命令即可。

---

## 第 4 步：生成个人访问令牌（PAT）

Git 用密码登录 GitHub 已经不可用了，需要用 Token 代替密码。

> **先排除一个岔路**：如果你看到 “Register for the GitHub Developer Program” 并要求填 “Product or company website”，**不要填，直接关掉**。GitHub Developer Program 是给「开发 GitHub API 集成应用」的人注册的，需要产品网站和支持邮箱。发布仓库、生成 Token、推送代码都不需要它。

**直达地址**（不用逐级点菜单）：

- 经典 Token：<https://github.com/settings/tokens> → 点 **Generate new token (classic)**
- 细粒度 Token：<https://github.com/settings/personal-access-tokens/new>

本教程用经典 Token 最简单：

1. 打开 <https://github.com/settings/tokens>
2. 点 **Generate new token (classic)**
3. Note 填：`WorkBuddy ERP AI portfolio`
4. Expiration 选 `90 days`（或 No expiration，但更安全的是定期换）
5. 勾选 **`repo`** 这一大项（展开后全选即可）
6. 点 **Generate token**
7. **立刻复制那串 `ghp_` 开头的字符串**——页面关掉后就看不到了

如果 GitHub 登录后仍跳到 Developer Program 页面，手动在浏览器地址栏输入上面的直达地址即可。

> 这个 Token 等同于密码。不要写进代码、不要发给我、不要提交到仓库。推送时 macOS 会弹窗问你，填进去后系统会存进钥匙串，以后就不用再填了。

---

## 第 5 步：关联远程并推送

把 `<你的GitHub用户名>` 换成真实用户名，执行：

```bash
git remote add origin https://github.com/<你的GitHub用户名>/sap-invoice-audit-copilot.git
git push -u origin main
```

第一次推送会弹出登录框：

- Username：填你的 GitHub 用户名
- Password：**填第 4 步复制的 Token**（不是 GitHub 登录密码）

推送成功后，刷新 GitHub 仓库页面，就能看到全部文件了。

---

## 第 6 步：部署成在线 Demo

1. 打开 <https://share.streamlit.io>
2. 用 GitHub 账号登录并授权
3. **New app** → 选择仓库 `sap-invoice-audit-copilot`
4. Main file path 填：`app/streamlit_app.py`
5. 点 **Deploy**

等 1–2 分钟，会得到一个类似 `https://xxx.streamlit.app` 的链接。把它填回 README 顶部的“在线 Demo”位置，再 push 一次：

```bash
git add README.md
git commit -m "Add live demo link"
git push
```

---

## 以后每次改文件，只需要这 3 条

```bash
git add .
git commit -m "这次改了什么"
git push
```

这就是 Git 的日常。不用每次都 init，也不用每次都 remote add。

---

## 常见错误对照表

| 报错 | 原因 | 解决 |
|---|---|---|
| `fatal: remote origin already exists` | 之前已经加过远程 | `git remote remove origin` 再重新 add |
| `Authentication failed` | Token 填错或过期 | 重新生成 Token，再 push |
| 页面要求注册 Developer Program | 走错入口，那是给 GitHub API 集成应用用的 | 关掉，直接访问 <https://github.com/settings/tokens> |
| `non-fast-forward` | GitHub 上有本地没有的提交 | `git pull --rebase origin main` 后再 push |
| `nothing to commit` | 没改动或已经提交过 | 正常现象，不用处理 |
| 页面 404 或部署失败 | 仓库是 Private 且未授权 | 先改 Public，或检查 Streamlit app 授权 |

---

## 安全提醒

- 仓库里已经用 `.gitignore` 排除了 `.env`、`.streamlit/secrets.toml`、`.venv`，不会把密钥或虚拟环境传上去。
- 如果你以后要接真实模型，**不要**把 API Key 写进代码或 README，只在 Streamlit Cloud 的 Secrets 里填。
- 一旦怀疑 Token 泄露，立刻去 GitHub Settings 里 Revoke，然后重新生成一个。

---

完成以上步骤后，你的作品就同时具备：
- GitHub 仓库（面试官看代码和 README）
- 在线 Demo 链接（面试官点开就能体验）
- 自动化测试与评测报告（证明不是玩具）
