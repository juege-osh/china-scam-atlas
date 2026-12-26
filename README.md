# 骗局实录 · China Scam Atlas

有人在车站借路费，怎么帮忙才稳妥？街边象棋残局，围观的人为什么一个劲儿催你下注？这里可以从具体案例查到原文，也能把经过讲成一期普通人听得懂的反诈节目。

[在线查案例](https://baizhan.osh.lol/sites/scams/) · [下载离线版和 Skill](https://github.com/juege-osh/china-scam-atlas/releases/latest/download/china-scam-atlas.zip) · [第 112 期「全民外贸」](https://baizhan.osh.lol/sites/scams/#A41adbf1ff5)

首版收录 **30,002 条案例记录、23,226 个来源页面、112 期口播稿**。同一篇警情周报可能包含多起事件。每条记录都有标题、50 至 200 字的经过和来源链接。每期节目另附名词解释和分段画面建议。

## 按手法找相似案例

只记得有人在街边摆棋盘，还说能教你赢？试试[街头象棋残局](https://baizhan.osh.lol/sites/scams/?topic=街头象棋残局)。如果还想看车站借路费的案例，打开「手法小类」，输入「车费」并勾选即可。[打开两类合并的结果](https://baizhan.osh.lol/sites/scams/?topic=街头象棋残局&topic=街头借路费)。

- 下拉框支持搜索和多选，勾选任意一类就能命中。再选场景或输入关键词，可以继续缩小范围。
- 主搜索框也搜小类名和同义词。试试「返利刷单」「象棋 残局」「借车费」。
- 点「按经历找」，用一两句话描述经过。比对在浏览器本地完成，关闭窗口会清空输入。请省略个人信息。
- 点「看相似案例」可看同类里用词最接近的几条。想挑视频选题，勾选「只看有口播稿」。
- 在线版的「复制筛选链接」会带上主搜索词和筛选条件，不会带上收藏或「按经历找」里的文字。分享前请检查主搜索词。

### 小类是怎么分的

v1.1.0 将 27,962 条记录归入 589 个具名小类，另有 2,040 条留在 14 个场景的「其他」中。每条记录只分到一个小类，原始分类仍然保留。这个数字只反映当前整理方式。

构建时先识别具体手法和相近的分类名称。对仍未分类的记录，按场景比较标题与经过中相邻两个字的组合，用 TF-IDF 降低常见字词的权重，再计算与各小类中心的余弦相似度。最高分不够高或前两名太接近，就留在「其他」。网页展示的相似度是两条文字的直接比较，标题比正文权重高。这个百分比不能说明两件事出自同一团伙，也不能判断谁违法。

## 想直接看案例

下载 ZIP，解压后双击文件夹里的 `index.html`。离线也能搜索、收藏和使用提词器。点开来源时需要联网。如果浏览器没有跳到对应段落，可以在原文里搜索详情页给出的定位词。

## 想在 Codex 里用

把解压后含有 `SKILL.md` 的 `china-scam-atlas` 文件夹放到 `~/.agents/skills/`，重新打开 Codex。也可以用 Git 安装到同一位置。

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
python3 scripts/atlas.py script 112
python3 scripts/atlas.py terms '回款'
python3 scripts/atlas.py check
python3 scripts/atlas.py export ./export
```

案例在 `assets/cases.json`，口播稿在 `assets/episodes.json`。增补流程见 [SKILL.md](SKILL.md)。修改后用 `python3 scripts/atlas.py build` 重建离线页。请保留已有案例编号和节目顺序，避免旧收藏和期号失效。

## 怎么判断一条记录能不能用

库里包含当事人投诉、媒体调查、警方通报和法院裁判。被收录不代表涉事方已被判有罪。引用前请打开原文，注意报道日期、案件进展和金额是谁说的。`check` 只做结构、长度和重复项检查，无法判定事实真伪或保证外链一直有效。

发现错误或希望撤下内容，请在 [Issues](https://github.com/juege-osh/china-scam-atlas/issues) 提供案例编号、公开出处和需更正的地方。请勿上传身份证、手机号、转账凭证或私人聊天记录。

## 授权

脚本、网页代码和 Skill 指令采用 [MIT](LICENSE)。本项目原创的案例摘要、口播稿、画面建议与名词解释采用 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)，使用时请注明「骗局实录 / juege-osh」、附仓库链接并注明改动。第三方报道、原文标题、定位引文及外链内容的权利归各自权利人所有。离线页内嵌的内容也按上述范围区分。
