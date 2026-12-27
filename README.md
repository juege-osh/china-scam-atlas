# 骗局实录 · China Scam Atlas

> **原作者 觉哥yyds**　｜　抖音 · 小红书 · B站<br>
> 仅供非商业使用。未经书面授权，禁止用于盈利。违者必依法追究。 [查看适用范围和旧版许可](https://github.com/juege-osh/china-scam-atlas/blob/master/LICENSE)

有人在车站借路费，怎么帮忙才稳妥？街边象棋残局，围观的人为什么一个劲儿催你下注？这里可以从具体案例查到原文，也能把经过讲成一期普通人听得懂的反诈节目。

[在线查案例](https://baizhan.osh.lol/sites/scams/) · [下载离线版和 Skill](https://github.com/juege-osh/china-scam-atlas/releases/latest/download/china-scam-atlas.zip) · [第 500 期「抢先注册小程序，广告费就来了吗」](https://baizhan.osh.lol/sites/scams/#Ab877305dc4)

本版收录 **30,002 条案例记录、23,226 个来源页面、500 期口播稿**。同一篇警情周报可能包含多起事件。每条记录都有标题、50 至 200 字的经过和来源链接。每期节目另附名词解释和分段画面建议。

## 按手法找相似案例

只记得有人在街边摆棋盘，还说能教你赢？试试[街头象棋残局](https://baizhan.osh.lol/sites/scams/?topic=街头象棋残局)。如果还想看车站借路费的案例，打开「手法小类」，输入「车费」并勾选即可。[打开两类合并的结果](https://baizhan.osh.lol/sites/scams/?topic=街头象棋残局&topic=街头借路费)。

- 下拉框支持搜索和多选，勾选任意一类就能命中。再选场景或输入关键词，可以继续缩小范围。
- 搜「微信免密支付游戏」，含任意一个词的案例都会显示。「微信」4 分、「免密」3 分、「支付」2 分、「游戏」1 分，命中就累加，同一个词只计一次。得分相同时，先看命中词数，再看标题和正文。把更关心的词写在前面，点 × 可移除某个词。场景、小类和收藏等筛选仍然有效。
- 主搜索框也搜小类名和同义词。试试「返利刷单」「象棋 残局」「借车费」。
- 点「按经历找」，用一两句话描述经过。比对在浏览器本地完成，关闭窗口会清空输入。请省略个人信息。
- 点「看相似案例」可看同类里用词最接近的几条。想挑视频选题，勾选「只看有口播稿」。
- 在线版的「复制筛选链接」会带上主搜索词和筛选条件，不会带上收藏或「按经历找」里的文字。分享前请检查主搜索词。

### 小类是怎么分的

v1.2.0 将 29,744 条记录归入 896 个具名小类，另有 258 条留在 14 个场景的「其他」中。每条记录只分到一个小类，原始分类仍然保留。这个数字只反映当前整理方式。

构建时先识别具体手法和相近的分类名称。对仍未分类的记录，按场景比较标题与经过中相邻两个字的组合，用 TF-IDF 降低常见字词的权重，再计算与各小类中心的余弦相似度。最高分不够高或前两名太接近，就留在「其他」。网页展示的相似度是两条文字的直接比较，标题比正文权重高。这个百分比不能说明两件事出自同一团伙，也不能判断谁违法。

## 想直接看案例

下载 ZIP，解压后双击文件夹里的 `index.html`。离线也能搜索、收藏和使用提词器。点开来源时需要联网。如果浏览器没有跳到对应段落，可以在原文里搜索详情页给出的定位词。

## 想在 Codex 里用

1. [下载完整包](https://github.com/juege-osh/china-scam-atlas/releases/latest/download/china-scam-atlas.zip)，解压后把整个 `china-scam-atlas` 文件夹放到个人主目录的 `.agents/skills/` 下。请保留 `assets`、`scripts` 和 `agents` 等子目录。
2. 确认安装路径是 `~/.agents/skills/china-scam-atlas/SKILL.md`，中间不要多套一层文件夹。Windows 的个人主目录可从资源管理器输入 `%USERPROFILE%` 打开。
3. 重新打开 Codex，输入「用 $china-scam-atlas 查第 500 期，列出标题和来源」。查库脚本需要 Python 3.10 或以上版本，无须额外安装库，也无须配置百站账号或专用 API 密钥。

也可以用 Git 安装到同一位置。

```sh
git clone --depth 1 https://github.com/juege-osh/china-scam-atlas.git ~/.agents/skills/china-scam-atlas
```

试着这样问：

> $china-scam-atlas 查一条街头象棋残局的案例，给我原文链接，讲清楚什么叫“托”。

> $china-scam-atlas 找到全民外贸那一期，把用户反映的情况和平台宣传分开讲，再给我四段画面建议。

## 想查数据或补案例

在仓库根目录运行，使用 Python 3.10 或更高版本，只需标准库。

```sh
python3 scripts/atlas.py find '全民外贸' --limit 1
python3 scripts/atlas.py topics '返利刷单'
python3 scripts/atlas.py find --topic 街头象棋残局 --topic 街头借路费 --limit 5
python3 scripts/atlas.py similar '有人在路边摆象棋残局，旁边一个人帮我支招' --limit 3
python3 scripts/test_topics.py
python3 scripts/atlas.py script 500
python3 scripts/atlas.py terms '回款'
python3 scripts/atlas.py check
python3 scripts/atlas.py export ./export
```

案例在 `assets/cases.json`，口播稿在 `assets/episodes.json`。增补流程见 [SKILL.md](SKILL.md)。修改后用 `python3 scripts/atlas.py build` 重建离线页。请保留已有案例编号和节目顺序，避免旧收藏和期号失效。

## 数据怎么流转

- `assets/cases.json` 保存案例，`assets/episodes.json` 用案例编号关联口播稿。Python 脚本负责校验、整理和构建。手工修订的小类在自动分类完成后生效。
- 浏览器直接运行 HTML、CSS 和 JavaScript。离线版把资料嵌在 `index.html` 里，线上版按版本加载并缓存 `atlas.json`。主搜索在浏览器里分词、算分、排序和高亮。收藏只保存在当前浏览器。
- 「按经历找」和「看相似案例」按相邻两个字的组合计算文字相似度。相似度与主搜索的关键词得分是两个不同的指标。
- Skill 使用本地 Python 脚本读取同一份数据，可以查库、导出和重建。仓库包含独立运行所需的文件，百站账号、订阅和全站搜索由百站单独提供。

## 怎么判断一条记录能不能用

库里包含当事人投诉、媒体调查、警方通报和法院裁判。被收录不代表涉事方已被判有罪。引用前请打开原文，注意报道日期、案件进展和金额是谁说的。`check` 只做结构、长度和重复项检查，无法判定事实真伪或保证外链一直有效。

发现错误或希望撤下内容，请在 [Issues](https://github.com/juege-osh/china-scam-atlas/issues) 提供案例编号、公开出处和需更正的地方。请勿上传身份证、手机号、转账凭证或私人聊天记录。

## 署名与使用许可

免费查阅、学习和做公益反诈科普，欢迎分享。转发时请保留「《骗局实录》原作者 觉哥yyds」、项目链接和报道出处，改编请注明改动。

自 v1.1.2 起，新增原创部分按[非商业使用许可](LICENSE)提供。未经书面授权，禁止打包出售、放入付费课程、用来带货或赚取广告分成。违者必依法追究。商业授权请通过抖音、小红书或 B站联系觉哥yyds。

旧版已按 [MIT](LICENSE-MIT.txt) 和 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 发布的部分继续适用原许可。报道、标题、引文及外链内容归各自权利人所有。
