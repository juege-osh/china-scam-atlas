#!/usr/bin/env python3
"""Build and query the offline index. No network, no third-party packages."""
from __future__ import annotations
import argparse,csv,hashlib,json,os,re,sqlite3,sys,tempfile,unicodedata
from decimal import Decimal,InvalidOperation
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit,quote
from datetime import date
from functools import lru_cache
from math import sqrt

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'assets'/'cases.json'
GROUPS={
'街头与民间':'街头 迷信 碰瓷 街骗 骗路费 江湖 魔术 古董 收藏 农村 乡村 庙会 算命 乞讨 彩票 街头游戏 民间 传统 祈福',
'购物与消费':'维修 上门服务 强迫消费 消费 美容 预付卡 装修 网购 直播购物 快递 中奖 票务 收藏品 交易 退款 退费 二手交易 电商 购物 二手 代购 服务 旅游消费',
'情感与交友':'婚恋 交友 社交 婚恋投资 婚恋博彩 婚恋传销 情感 骗婚 相亲 婚恋交友 网恋 恋爱 彩礼',
'求职与兼职':'求职 兼职 任务返利 培训 招聘 就业 刷单 劳务 出国务工 招转培',
'投资与集资':'投资 集资 虚拟币 网络理财 荐股诈骗 黄金投资 虚拟货币 保险诈骗 影视投资 非法集资 原始股 私募基金 高息借款 集资诈骗 电商返利 资产解冻 外汇投资 基金诈骗 期货诈骗 投资软件 农业集资 传销 金融 理财 保险 股票 基金 证券 期货 外汇 黄金 非法吸存 炒股',
'贷款与支付':'贷款 银行卡 换汇 征信 支付 借贷 信用卡 兑换 贷款诈骗 借款 担保 银行',
'冒充身份':'冒充客服 冒充公检法 冒充政府部门 冒充熟人 冒充社保 冒充机关 熟人 电信 二次诈骗 冒充领导 冒充公职人员 冒充身份 公检法 冒充军警 假冒客服 冒充亲友',
'养老与健康':'养老 保健 医疗 社保 医美 就医 医保 养生 医药 老年 健康',
'住房与出行':'租房 出行 旅游 车辆 房产 房屋 汽车 交通 机票 酒店 买房 购房 房屋租赁 租车 二手车 车险',
'教育与海外':'教育 留学 体育 比赛 考试 招生 海外 跨境 校园 留学生 移民 学历 资格证 培训招生',
'企业与商户':'企业 网店 商户 工程 商家受骗 商业 合同 采购 合同诈骗 外贸 商家 创业 加盟 公司 招商 招投标 经营 贸易 供应链',
'网络与游戏':'游戏 网络 社交平台 游戏交易 追星 网络游戏 虚假平台 账号 直播 直播打赏 互联网 盗号 短视频',
'拦截与救助':'成功劝阻 成功拦截 公益 劝阻 反诈劝阻 慈善 及时止损 成功止损 警方劝阻 止损 拦截 救助',
'保险与补贴':'保险 保险诈骗 车险 工伤保险 保险佣金诈骗 商业保险 补贴 惠农补贴 低保 养老金冒领 保险理赔 盗领 事故骗保',
}
GR={x:g for g,v in GROUPS.items() for x in v.split()}
def grouping(cat):
 if cat in GR:return GR[cat]
 for pattern,group in [('虚假募捐|虚假慈善|虚假资质诈骗', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('点卡诈骗', '网络与游戏'), ('论文代写诈骗|替考诈骗|出国诈骗', '教育与海外'), ('代订诈骗', '住房与出行'), ('假编制诈骗', '求职与兼职')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假推销诈骗|宿舍推销', '购物与消费'), ('假冒老乡诈骗', '街头与民间'), ('假汇款单', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('空头支票', '企业与商户'), ('面交诈骗|虚构险情|悬赏诈骗', '街头与民间'), ('赌石诈骗|翡翠诈骗|虚假回购诈骗', '购物与消费'), ('冒收税费|虚假续费诈骗', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('遗产诈骗', '冒充身份'), ('奢侈品诈骗', '购物与消费'), ('财务诈骗', '企业与商户'), ('虚构婚事诈骗', '情感与交友'), ('诱骗控制人身自由', '拦截与救助')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('强迫交易', '购物与消费'), ('代缴学费诈骗', '教育与海外'), ('代赌诈骗|恶意软件诈骗', '网络与游戏'), ('项目诈骗|虚假赔偿', '企业与商户'), ('请托办事', '冒充身份'), ('虚假清退', '投资与集资')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假借用|骗取个人信息|虚假讨喜诈骗', '街头与民间'), ('冒用职权诈骗|虚假活动诈骗|虚假罚款诈骗|冒用身份诈骗', '冒充身份'), ('通行费诈骗', '住房与出行'), ('虚假还款', '贷款与支付'), ('代销诈骗', '企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('骗借财物', '街头与民间'), ('虚假售地', '住房与出行')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('车牌指标诈骗|落户诈骗', '住房与出行'), ('出版诈骗|转学诈骗|学历认证诈骗', '教育与海外'), ('虚假鉴定诈骗', '购物与消费'), ('冒用机构名义|虚构困难诈骗', '冒充身份'), ('骗薪诈骗', '企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('合作诈骗|虚假送货|诱骗交易', '企业与商户'), ('补偿款诈骗', '保险与补贴'), ('拾物平分|寻宝诈骗|实物诈骗', '街头与民间'), ('假冒义诊', '养老与健康'), ('加工诈骗', '求职与兼职'), ('伪造票券', '购物与消费'), ('建房诈骗', '住房与出行')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('丢包诈骗', '街头与民间'), ('话费诈骗|虚构亲属遇险|虚假补偿|证件诈骗', '冒充身份'), ('代考诈骗', '教育与海外'), ('虚假单据诈骗|诱骗转账', '企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假领养诈骗', '购物与消费'), ('商贸诈骗|凭证诈骗', '企业与商户'), ('学历诈骗', '教育与海外'), ('假冒僧人', '街头与民间'), ('维权诈骗', '冒充身份'), ('汇款诈骗', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('线下诈骗|虚假线索|古董诈骗', '街头与民间')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('招摇撞骗|冒名诈骗', '冒充身份'), ('钓鱼网站|虚假涨粉', '网络与游戏'), ('虚假网银', '贷款与支付'), ('就业诈骗', '求职与兼职')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假就业诈骗', '求职与兼职')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假合作', '企业与商户'), ('虚假赠予', '冒充身份'), ('虚假怀孕', '情感与交友'), ('虚假预订', '住房与出行')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('付款码诈骗', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('借用财物诈骗', '街头与民间'), ('假冒银行客服|包裹诈骗', '冒充身份'), ('校园话费诈骗', '教育与海外')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('伪造司法文书', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('重金求子|虚假继承', '情感与交友')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('论文代写代发诈骗', '教育与海外'), ('虚假订货', '企业与商户'), ('借车诈骗|拼车诈骗|包车诈骗', '住房与出行'), ('虚假打榜', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('重复出售|虚假兑奖', '购物与消费'), ('掉钱诈骗|兑换诈骗', '街头与民间'), ('虚假售车', '住房与出行'), ('虚构身份诈骗|虚假捐赠', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('外币诈骗|跨境汇款诈骗', '贷款与支付'), ('医托诈骗', '养老与健康'), ('欺诈发行', '投资与集资'), ('交易诈骗|虚假收费', '购物与消费'), ('商务诈骗|虚假订餐', '企业与商户'), ('代驾诈骗', '住房与出行')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('扫码诈骗', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('变钱诈骗', '街头与民间'), ('虚假敲诈', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('摩托车交易|试车诈骗|虚假售票', '购物与消费'), ('驾考诈骗', '教育与海外'), ('虚假承包', '企业与商户'), ('找零诈骗', '街头与民间'), ('色情诈骗', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('摩托车交易|虚假返现|中介诈骗', '购物与消费'), ('征信诈骗|保证金诈骗', '贷款与支付'), ('财产险诈骗', '保险与补贴')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('校园诈骗|跨境电诈', '教育与海外'), ('招录诈骗|手工外发', '求职与兼职'), ('劣质饲料', '购物与消费'), ('虚假求助', '街头与民间'), ('色情敲诈|其他电诈|诈骗引流', '网络与游戏'), ('反诈追款', '拦截与救助')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假饲料|订货诈骗', '购物与消费'), ('骗取赔偿|虚构事故', '保险与补贴'), ('亲友诈骗|寻人诈骗', '冒充身份'), ('奖学金诈骗|职称诈骗|境外电诈诱骗', '教育与海外'), ('换钱诈骗', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假货|劣质种子|电信资费', '购物与消费'), ('职务诈骗', '企业与商户'), ('公益慈善|慈善诈骗|冒名收费|追损诈骗', '冒充身份'), ('移民诈骗', '教育与海外'), ('电诈预警', '拦截与救助'), ('职场', '求职与兼职')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('寄递诈骗|会销骗局', '购物与消费'), ('购销诈骗', '企业与商户'), ('虚假身份|冒名转账|代办', '冒充身份'), ('虚假账单|出借账户|银行诈骗|涉诈账户出借|诈骗赃款', '贷款与支付'), ('钓鱼诈骗|个人信息倒卖|电诈帮凶|敲诈勒索', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('冒用厂名', '购物与消费'), ('转移诈骗赃款', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('银行卡诈骗|虚假银行', '贷款与支付'), ('虚假关系|虚假办事', '冒充身份'), ('虚假创业', '投资与集资')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('捡物分钱|捡物|掉包', '街头与民间'), ('虚假赠送|虚假拼单|会销诈骗', '购物与消费'), ('虚假拼房|虚假订房', '住房与出行'), ('请托诈骗|假银行', '冒充身份'), ('手工外发诈骗', '求职与兼职'), ('邮箱诈骗|虚假代充|钓鱼软件|电诈工具', '网络与游戏'), ('出租银行卡|转移赃款', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('手机掉包|捡钱|借路费|借物诈骗|街头|恐吓', '街头与民间'), ('虚假赠品|虚假广告|中奖诈骗|冒用品牌|缺斤少两|虚构原价|虚假销量|翻新机|虚假助力返现|促销纠纷|积分诈骗|假货诈骗', '购物与消费'), ('骗彩礼|婚托|征婚', '情感与交友'), ('学历提升|校园推销|虚假课程', '教育与海外'), ('熟人诈骗|关系诈骗|办事诈骗|虚假背书', '冒充身份'), ('承包诈骗|虚假推广', '企业与商户'), ('远程控制|域名诈骗|充值诈骗|虚假充值|侵犯个人信息|涉诈电话卡|电诈关联犯罪', '网络与游戏'), ('银行卡盗取|涉诈运现|虚假提额', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假公益|虚假律师函|领奖', '冒充身份'), ('论文代发|升学', '教育与海外'), ('短信诈骗|色情引流|虚假软件|钓鱼邮件', '网络与游戏'), ('职场诈骗', '求职与兼职')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('代办资质|虚假中介', '企业与商户'), ('远程操控|色情诱导|网络诈骗|账号盗用', '网络与游戏'), ('食品标签|减肥产品|消费纠纷', '购物与消费'), ('伪造遗嘱|维权追损', '冒充身份'), ('教辅', '教育与海外')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假种薯|假农资|假冒农资|假劣肥料|旧机回收|门票转让|购买门票', '购物与消费'), ('骗税|退税|虚假诉讼|发票诈骗|股东纠纷', '企业与商户'), ('虚假游戏|购买皮肤|网络敲诈|盗号|手机木马', '网络与游戏'), ('工伤|救助金|领补贴|骗取待遇', '保险与补贴')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('网恋诈骗', '情感与交友'), ('假警察办事|恐吓诈骗', '冒充身份'), ('旧机回收压价|邮寄贵重物品诈骗', '购物与消费'), ('钓鱼链接', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('收款账户篡改|业务结算', '企业与商户'), ('种子标签|代办诈骗|虚假代办', '购物与消费'), ('慈善募捐|电话诈骗|虚假追损', '冒充身份'), ('骗取实名卡', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('婚宴|假冒饲料|假劣种|假冒种|假劣农', '购物与消费'), ('假军|安全账户|虚假法务', '冒充身份'), ('线下交付|收金|虚假解冻', '贷款与支付'), ('虚假业务结算', '企业与商户'), ('共享屏幕|屏幕共享', '网络与游戏'), ('电诈追赃', '拦截与救助'), ('供养金', '保险与补贴')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('裸聊|电信诈骗|虚假福利|钓鱼短信|网络敲诈', '网络与游戏'), ('票务|食品宣传|积分兑换', '购物与消费'), ('商务邮件|科研经费', '企业与商户'), ('校园贷|资金转移', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('肥料|假冒电器|翻新手机|假冒产品|肥料|地膜|种苗|假兽药', '购物与消费'), ('征兵|假军人|假军官', '冒充身份'), ('ETC', '住房与出行'), ('虚假项目', '投资与集资')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('海关|缉私|报关|退税|虚假诉讼', '企业与商户'), ('假种子|假农药|假化肥|假农资|体育赛事|演出门票|演唱会|购票|球票|演出代购', '购物与消费'), ('军校|招生入学', '教育与海外'), ('救助|低保|补助|金补贴|骗领|冒领|社会保障|失业保险|骗保', '保险与补贴'), ('博彩|网络赌博|手游|游戏交易|账号交易', '网络与游戏')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('食品冒牌|虚假宣传|虚假奖励|演唱会', '购物与消费'), ('过磅诈骗|出口退税|虚假诉讼', '企业与商户'), ('骗取补贴|社保骗|保险理赔|医保骗|交通骗保', '保险与补贴')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('日期造假|虚假评价', '购物与消费'), ('外卖店铺', '企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('停车收费', '住房与出行'), ('到付包裹|价格欺诈|短斤少两|服装鞋帽|^充值$', '购物与消费'), ('养生产品', '养老与健康')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('借用手机|虚假中奖', '街头与民间'), ('店铺账款|棉花贸易', '企业与商户'), ('租机贷', '贷款与支付'), ('代办户口', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('婚宴冒亲', '街头与民间'), ('婚纱旅拍|会销返款|山寨手机|手机靓号|虚假产品营销|运费诈骗|奢侈品交易', '购物与消费'), ('托人销案', '冒充身份')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假皇室资产|内部股诈骗', '投资与集资'), ('虚假征信|失信名单骗局', '贷款与支付'), ('虚假交易|回收名酒转售|茶叶产地冒用|假冒饮料|仿古字画', '购物与消费'), ('内供房|冒名出租', '住房与出行'), ('童星招募|假品牌走秀|综艺录制名额|童星包装', '求职与兼职'), ('代办资格|艺考录取', '教育与海外')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('开锁加价|补漏强卖|桶装水冒牌|隐瞒购前大修|疏通剂高价推销|堵锁卖锁|奶粉冒牌|假羊奶粉|假蜂蜜|假普洱', '购物与消费')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('事故车隐瞒|折扣加油卡|代办车牌|假车企回馈|加油副卡代充|泡水车隐瞒', '住房与出行'), ('低价手机|充值送手机|电脑以旧充新|内部购机|免费学习机|赠机套餐|手机换购|电脑装机|电脑翻新|饮用水造假', '购物与消费'), ('月嫂中介|虚假招募|虚假应聘', '求职与兼职'), ('冒用银行卡|虚假银行项目|虚假催收|征信骗局', '贷款与支付'), ('免费义诊', '养老与健康'), ('伪造法院文书', '冒充身份'), ('论文发表', '教育与海外')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('古董鉴定|鉴宝|赌局|掉包分钱|旧物回收|骗捐|假支教募捐|假公益摆拍', '街头与民间'), ('景区|乐园假票|长租公寓', '住房与出行'), ('假期刊|假编辑约稿|假画展征稿|外币兑换', '教育与海外'), ('假名医|养生理疗|假专家问诊|精油按摩', '养老与健康'), ('假记者|假媒体|托关系|假荣誉', '冒充身份'), ('营业款|食堂承包|虚假订单|客户资料倒卖|赠品骗领', '企业与商户'), ('虚假转账|虚假付款', '贷款与支付'), ('免费探店', '求职与兼职'), ('假助农带货|橱柜|假冒水泥|假玉|伪造储值余额|话费代充|球鞋|虚假赠礼|演唱会|建材交易|食品造假', '购物与消费')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假客服|托人减刑|酒驾捞人|找关系销案|假殡仪馆职员|账户冒用', '冒充身份'), ('雇主责任险|佣金骗领|惠农', '保险与补贴'), ('摄影|艺术照|写真|领宠|话费充值|少儿选秀|虚假评选', '购物与消费'), ('驾照|驾校', '住房与出行'), ('寄拍|探店招募|有偿帮带', '求职与兼职'), ('虚构订货|代理|营业款|履约保证金', '企业与商户'), ('线下交款|网贷|第三方代付|办卡', '贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('虚假促销|演唱会门票|销量造假','购物与消费'),('生育津贴|重复报销|代办退休','保险与补贴'),('冒名就医|虚假诊疗|虚假检测','养老与健康'),('假消防检查','冒充身份'),('假熟人扒窃','街头与民间'),('假军官骗婚','情感与交友'),('课程收费','教育与海外'),('变相放贷|客户资金挪用|线下交金','贷款与支付')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('假出土|埋宝|假刮奖卡|假冒鉴定|中奖拉环|收玉|假遗嘱|古币|麻将|诈赌|假古董','街头与民间'),('售假|假进口|成分虚标|冒牌眼镜|假渠道货|假种子|假冒化妆品|检测报告|产地造假|床品|冒接安装|虚假功效','购物与消费'),('套路贷|典当','贷款与支付'),('招嫖|未成年人','网络与游戏'),('虚假核销|商用设备','企业与商户'),('截留保费','保险与补贴'),('拼车丢包','住房与出行'),('投稿','教育与海外')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('掺假|假酒|假烟|数码|称重|以次充好|虚假原产地','购物与消费'),('假僧|化缘|乞讨|假丧|香火钱|借物评估|冒卖林木|婚宴冒客','街头与民间'),('保障房|福利房|假房主|房东|房源|回迁房|租房|一房多租|中介过户|内部车','住房与出行'),('闪婚','情感与交友'),('身份冒用','冒充身份'),('重疾险|骗税|贴息','保险与补贴'),('冒名转贷|联保|假装付款','贷款与支付'),('高息揽储','投资与集资'),('粮食购销|合资建桥|店铺转让|煤炭|农产品代销|出口|骗货|欠薪','企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('安置房|经济适用房|一房多卖|物业|车站|虚假车源','住房与出行'),('拍卖|假币','街头与民间'),('冒牌烟草|储值卡|假冒名酒','购物与消费'),('^敲诈$|视频敲诈','网络与游戏'),('预支工资|代加工','求职与兼职'),('伪造印章|项目批复|虚构军事基地项目|内部订单|鱼苗预订|截留运费|冒名签单','企业与商户')]:
  if re.search(pattern,cat):return group
 for pattern,group in [('计量|家纺$|^烟酒$|家具|^手机$|殡葬|^手表$|^食品$|^服饰$|婚庆|^加油$','购物与消费'),('博彩','网络与游戏'),('电厂项目|土石方|批发|砖厂股份|小单履约','企业与商户'),('退保|投保|骗赔|骗贴息','保险与补贴'),('车主转租','住房与出行'),('网课','教育与海外')]:
  if re.search(pattern,cat):return group
 for p,g in [('医保|社保|养老服务|看病|医院|报销医药','养老与健康'),('保险|低保|骗保|住院津贴|意外险|冒领|补贴|补助|骗补|惠农款|理赔|碰撞索赔|骑手险|赔偿款|索赔|寿险|保单','保险与补贴'),('虚假诉讼|借条|伪造票据|冒名办卡|寄金|骗贷|抵债|借据','贷款与支付'),('验收|发包|施工|网店|收购|资金拆借|代运营|经商|投标|货源|虚开发票|化工|建设|合同|公司|原料|工程|供销|商铺装修|招标|合作社','企业与商户'),('拆迁|危房|交车|改建|搬迁|产权|搬运','住房与出行'),('动漫|模型机|内购|超市|百货|消费|买家|货到付款|代发货|宠物|零售','购物与消费'),('旧币|藏品|古玩字画|收藏|银元|古钱币','街头与民间'),('历史案件','街头与民间')]:
  if re.search(p,cat):return g
 for p,g in [('运输|货运|物流|住宿|搬家|网约车|车票|行李|二手车','住房与出行'),('工伤|失业保险|养老险|保健|医保','养老与健康'),('项目分包|中标|材料出库|赊购|赊货|算力订单|骗租建材|工地|农产品骗购|粮食交易|商业|货款|商标|供销|合伙经营|企业融资','企业与商户'),('储备油|保险|寿险|两融|集币|股票|融资租赁|债权','投资与集资'),('债务|取款|公积金|骗贷|车贷|信贷|销卡|分期|花呗|信用卡|汇票|存单|垫资|套现|过账|洗钱|担保|现金|借钱','贷款与支付'),('文玩|牌局|土地|畜牧|养殖|赶集|农贸|庄稼|果农|牲畜|地摊|药材|换钞','街头与民间'),('宠物|抽奖|电信业务|珠宝|团购|退订|美发|理发|上门|修理|酒店预订|充值卡|餐饮|退押金|优惠券|退票|红包返利|发货','购物与消费')]:
  if re.search(p,cat):return g
 for p,g in [('留学|海外|入学|择校|考试|培训招生','教育与海外'),('酒托|茶托|饭托','情感与交友'),('绑架|黑吃黑','冒充身份'),('入股|商铺返租|保险佣金|资产解冻|茶叶回购','投资与集资'),('车位|法拍房|拍卖房|购房|售房','住房与出行'),('票据|过桥资金|还贷|取现|盗刷|抵押|借款','贷款与支付'),('代购|补贴购物','购物与消费'),('卖房|买房','住房与出行'),('办证|调包','街头与民间'),('红包|彩票|赌博','网络与游戏'),('经销|供货|货源|合伙|倒货|开店|商业代理','企业与商户')]:
  if re.search(p,cat):return g
 for pat,g in [('防骗拦截|拦截|及时劝阻','拦截与救助'),('婚恋|婚介|相亲|交友|情感|婚姻|恋爱','情感与交友'),('冒充|假冒身份|假扮|仿冒','冒充身份'),('借贷|质押|贷款|信用|融资贷|换汇|支付','贷款与支付'),('返利|投资|融资|基金|理财|传销|集资|证券|配资|私募|券商|数字资产|数字藏品|原始股|存款|炒股|股权|期货|黄金|股票|虚拟|债券|保单|荐股|外汇|金融|资金盘','投资与集资'),('劝阻|拦截|脱身|救助|追回|挽损|止损|识破','拦截与救助'),('养老|医院|老人|保健|健康|医疗|医保|社保|药','养老与健康'),('兼职|招聘|工作|求职|招工|劳务|务工|刷单','求职与兼职'),('教育|票证|考证|学生|学校|留学|海外|培训|考试|校外|助学|高考|招生','教育与海外'),('企业|商户|商家|工程|合同|经营|厂商|生意|加盟|招商|采购|外贸','企业与商户'),('住房|房屋|租赁|出行|客运|旅游|机票|买房|房产|汽车|交通|婚房|车辆|酒店|车险|车行|购车|租车','住房与出行'),('网游|游戏|网络|账号|社交|直播|追星|粉丝','网络与游戏'),('街|民间|路边|碰瓷|古玩|乡村|农村|迷信|集市|农资|农业|农户|祈福|算命|民俗|民俗|神医|算卦|宗教','街头与民间'),('消费|购物|退费|买卖|卖货|会员|商品|预付|平台|美容|家政|电商|家电|维修|网购|服务|退款|退货|销售|装修|快递|二手','购物与消费')]:
  if re.search(pat,cat):return g
 return '其他案例'
KEYS={
'屏幕共享|共享屏幕|远程会议':r'共享屏幕|共享手机屏幕|屏幕共享|屏幕分享|分享屏幕',
'线下取现|现金交付|上门取钱|现金转交':r'取现|上门收取现金|交付现金|现金交给|现金放在|上门取走',
'买票|演唱会门票|票务|抢票':r'演唱会|购票平台|抢票|演出票',
'招生|学位|择校|保录取':r'保录|择校|招生|入学名额|学位费|办理.{0,6}学位',
'假快递|陌生快递|快递骗局':r'陌生快递|陌生包裹|快递包裹|快递里|收到.{0,5}快递',
'冒充客服|假客服|客服诈骗':r'假客服|冒充.{0,9}客服|自称.{0,9}客服',
'路费|借路费|没钱回家|车费|讨路费|火车票|没钱买票':r'路费|买票回家|回程票|没钱打车|回家的钱|车费回家',
'象棋|残局|棋局|棋摊':r'棋[局摊盘]|残局|象棋|赢棋',
'杀猪盘|网恋投资|交友投资|情感投资':r'婚恋投资|婚恋博彩|杀猪盘|婚恋传销|(?:恋爱|网恋|交友|相亲|恋人|男友|女友|感情).{0,80}(?:投资|充值|炒股|博彩|理财|炒币|购彩金)',
'刷单|刷单返利|刷销量':r'刷单|垫资任务|垫付.{0,6}佣金|任务返利|做任务.{0,6}返',
'公检法|假警察|冒充公安|假警官':r'公检法|假警察|假警官|冒充.{0,5}(?:公安|警察|警官|民警)|假民警',
'AI|人工智能|换脸|深度伪造':r'人工智能|换脸|AI合成|AI拟声|深度伪造|AI换',
'裸聊|视频敲诈':r'裸聊|不雅视频',
'彩礼|骗婚|结婚':r'骗婚|结婚|彩礼',
'招转培|培训贷':r'招转培|培训贷|实训费|培训.{0,6}分期',
'保健品|养生':r'保健品|养生|保健食品',
'电诈|电信诈骗':r'电信|电诈|冒充客服|冒充公检法|虚假网贷',
'房租|租房|房东':r'租房|房租|二房东|租金|门面房',
'拆东墙补西墙|庞氏骗局|借新还旧':r'借新还旧|拆东墙补西墙|庞氏|拿后来|后来.{0,12}前面|新钱还旧|后面交的钱付',
'传销|拉人头':r'传销|下线.{0,10}返利|拉人头',
'电商|网购':r'网购|网上购物|电商|购物平台|网店',
'小孩|孩子|未成年人':r'未成年|小孩|初中生|小学生|小朋友|[一二三四五六]年级|少年',
'老年人|老人|大爷|大妈|老奶奶|老年|老头|老太太':r'老人|老太太|老奶奶|大爷|大妈|老年|退休|八旬|七旬|六旬|九旬',
'诈骗未遂|劝阻|拦截|成功止损|及时止损':r'成功劝阻|成功拦截|拦截|及时制止|保住了|及时止损|当场劝阻',
'棋牌|赌博|博彩':r'赌博|赌局|博彩|赌球|押注|下注',
}
def norm(s):return re.sub(r'[^\u4e00-\u9fff0-9a-z]','',unicodedata.normalize('NFKC',s).casefold())
def read(p):
 return json.loads(Path(p).read_text(encoding='utf8'))
def atomic(p,s):
 p=Path(p);p.parent.mkdir(exist_ok=True,parents=True)
 with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=p.parent,delete=False) as f:f.write(s)
 os.replace(f.name,p)
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def original(r):
 u=r['url']
 if '#' in u or len(r['anchor'])>32:return u
 return u+'#:~:text='+quote(r['anchor'],safe='').replace('-','%2D')
_ch_digits=str.maketrans('零〇一二三四五六七八九两','001234567892')
_units=(('亿',100000000),('万',10000),('千',1000),('百',100),('十',10))
_amt=re.compile(r'(?<![\d.])([0-9零〇一二三四五六七八九两十百千万亿]+(?:[点.]\d+)?[万亿]?)(?:余|多|来)?(?:块钱|块|元|人民币)')
def cn_number(s):
 s=s.translate(_ch_digits).replace('点','.')
 for u,n in _units:
  if u in s:
   a,b=s.split(u,1)
   if u in b or (not a and u!='十'):raise ValueError(s)
   v=cn_number(a) if a else Decimal(1)
   if n>=100 and len(b)==1 and b.isdecimal():return v*n+Decimal(b)*(n//10)
   return v*n+(cn_number(b) if b else 0)
 return Decimal(s)
def numbers(text):
 out=set()
 for phrase in _amt.findall(text.replace(',','')):
  try:v=cn_number(phrase)
  except (ValueError,InvalidOperation):continue
  if not (0<v<10**15):continue
  out.add(format(v.normalize(),'f'))
 return sorted(out)
@lru_cache(maxsize=1)
def topic_aliases():
 return [(re.compile(p),words) for p,words in read(ROOT/'assets'/'topic-aliases.json')]

@lru_cache(maxsize=4096)
def topic_text(name):
 return ' '.join([norm(name)]+[v for pattern,v in topic_aliases() if pattern.search(name)])

def vocabulary_for(data):
 vocab=set('微信 支付宝 云闪付 免密 支付 扣款 小额 自动 续费 话费 扫码 付款 收款 二维码 付款码 收款码 银行卡 信用卡 银行 转账 汇款 交易 手机 短信 验证码 密码 账户 账号 客服 老人 学生 大学生 老年人 孩子 女子 男子 快递 退款 退货 理赔 网购 保险 直播 网络 视频 贷款 充值 兼职 刷单 返利 冒充 屏幕 共享 远程 控制 网恋 投资 交友 诈骗 骗子 盗刷 盗用 绑定 免费 微信群 红包 购物 中奖 骗局 平台 订单 机票 退票 航班 改签 取消 会员 服务 北京 上海 广州 深圳 杭州 成都 重庆 南京 武汉 西安'.split())
 for name in {r.get('topic','') for r in data}:
  for text in topic_text(name).split():
   for i in range(len(text)):
    for n in range(2,min(8,len(text)-i)+1):vocab.add(text[i:i+n])
 return vocab

def split_words(word,vocab):
 if len(word)>64:return [word]
 if word in ('刷单返利','网恋投资','象棋残局'):return [word[:2],word[2:]]
 plain=re.sub('(?:诈骗案例|骗局案例|诈骗案|骗局|案例)$','',word)
 if len(plain)>=2 and plain!=word:return split_words(plain,vocab)
 if len(word)<4:return [word]
 best={0:[]}
 for i in range(len(word)):
  if i not in best:continue
  for k in range(2,min(8,len(word)-i)+1):
   part=word[i:i+k]
   if part in vocab and (i+k not in best or len(best[i+k])>len(best[i])+1):
    best[i+k]=best[i]+[part]
 if len(word) in best:return best[len(word)]
 for k in range(min(10,len(word)-2),1,-1):
  if word[-k:] in vocab:return [word[:-k],word[-k:]]
  if word[:k] in vocab:return [word[:k],word[k:]]
 return [word]

def make_query(data,query):
 vocab=vocabulary_for(data)
 terms=[]
 query=re.sub(r'(?<=\d),(?=\d{3}(?!\d))','',unicodedata.normalize('NFKC',query))
 for word in re.split(r'[\s,，、]+',query):
  w=norm(word)
  if w:terms.append((w,split_words(w,vocab),set(numbers(word)) if _amt.fullmatch(word) else None))
 return terms

def weighted_terms(query):
 # Keep the first occurrence, including equivalent spellings of an amount.
 terms={}
 for word,parts,amounts in query:
  if amounts:
   key=('amount',tuple(sorted(amounts)))
   terms.setdefault(key,(word,amounts,word))
  else:
   for term in parts:
    terms.setdefault(term,(term,None,word if len(parts)==1 else term))
 n=len(terms)
 return [(term,amounts,alias,n-i) for i,(term,amounts,alias) in enumerate(terms.values())]

def relevance(r,terms):
 title,desc=norm(r.get('title','')),norm(r.get('desc',''))
 host=urlsplit(r.get('url','')).hostname or ''
 hay=' '.join([title,desc,norm(host),topic_text(r.get('topic',''))]+[norm(r.get(k,'')) for k in ('cat','group','tags','aliases','src','method')])
 points=count=in_title=in_body=0
 for term,amounts,alias,weight in terms:
  hit=bool(amounts.intersection(r.get('amounts',[]))) if amounts else term in hay or alias in hay
  if hit:
   points+=weight
   count+=1
   if alias in title:in_title+=1
   elif alias in desc:in_body+=1
 return points,count,in_title,in_body

def ranked_cases(data,query):
 terms=weighted_terms(query)
 if not terms:return list(data)
 scored=((relevance(r,terms),r) for r in data)
 return [r for score,r in sorted((pair for pair in scored if pair[0][0]),key=lambda pair:pair[0],reverse=True)]

def matches(r,query):
 if isinstance(query,str):query=make_query([r],query)
 return not query or relevance(r,weighted_terms(query))[0]>0

def vector(row):
 out={}
 for k,weight in [('title',3),('desc',1)]:
  s=re.sub(r'[\d零一二三四五六七八九十百千万亿元]+',' ',norm(row[k]))
  for i in range(len(s)-1):
   word=s[i:i+2]
   if ' ' not in word:out.setdefault(word,weight)
 length=sqrt(sum(v*v for v in out.values())) or 1
 return {k:v/length for k,v in out.items()}

def similar(rows,reference):
 source=vector(reference)
 for row in rows:
  if reference.get('id')==row['id']:continue
  if reference.get('topic') and reference['topic']!=row['topic']:continue
  target=vector(row)
  score=sum(weight*target.get(k,0) for k,weight in source.items())
  if score>0:yield score,row

def enrich(x):
 r={k:x[k].strip() for k in ('title','desc','src','url','anchor','cat')}
 for k in ('id','reviewed','group','aliases','method','topicOverride'):
  if x.get(k):r[k]=x[k]
 if not r.get('id'):r['id']='A'+hashlib.sha256((r['url']+'|'+r['title']).encode()).hexdigest()[:10]
 r.setdefault('reviewed',date.today().isoformat())
 r.setdefault('group',grouping(r['cat']))
 ts=r['title']+' '+r['desc']+' '+r['cat']
 r['tags']=' '.join(s.replace('|',' ') for s,rx in KEYS.items() if re.search(rx,ts,re.I))
 if re.search('祖传象棋|象棋.{0,15}鉴定',ts):
  r['tags']=r['tags'].replace('象棋 残局 棋局 棋摊','').strip()
 r['amounts']=numbers(r['title']+'。'+r['desc'])
 return r
def validate(data):
 methods=[norm(r['method']) for r in data if r.get('method')]
 assert all(methods) and len(set(methods))==len(methods),'请先合并重复的骗术索引'
 fields=['title','desc','src','url','anchor','cat']
 seen={k:{} for k in ('id','title','desc','source')}
 for idx,x in enumerate(data,1):
  for f in fields:
   if not isinstance(x.get(f),str) or not x[f].strip():raise ValueError((idx,'缺少内容',f))
  if 'topicOverride' in x and not re.fullmatch(r'[一-鿿a-zA-Z0-9·]{2,28}',str(x['topicOverride'])):raise ValueError((idx,'小类名称',x['title']))
  if not 50<=len(x['desc'])<=200:raise ValueError((idx,'字数',x['title'],len(x['desc'])))
  if re.search(r'(?<!\d)1[3-9]\d{9}(?!\d)|(?<!\d)\d{16,19}(?!\d)',x['desc']):raise ValueError((idx,'疑似个人信息',x['title']))
  u=urlsplit(x['url'])
  if u.scheme not in ('https','http') or not u.hostname or u.username or u.password or any(c.isspace() for c in x['url']):raise ValueError((idx,'网址',x['title']))
  if re.search(r'待核|占位|待补全|待填',x['title']+x['desc']):raise ValueError((idx,'待核',x['title']))
  if x.get('group') not in [*GROUPS,'其他案例']:raise ValueError((idx,'分组',x['title']))
  for key,s in [('id',x['id']),('title',norm(x['title'])),('desc',norm(x['desc'])),('source',x['url'].split('#')[0]+'|'+norm(x['anchor']))]:
   if s in seen[key]:raise ValueError((idx,seen[key][s],key,x['title']))
   seen[key][s]=idx
 if not data:raise ValueError('案例为空')
 return {'案例':len(data),'来源页面':len({x['url'] for x in data}),'来源域名':len({urlsplit(x['url']).hostname for x in data}),'最短':min(len(x['desc']) for x in data),'最长':max(len(x['desc']) for x in data),'分类':Counter(x['group'] for x in data)}
def episodes(data,root=ROOT):
 byid={x['id']:x for x in data}
 path=root/'assets'/'episodes.json'
 scripts=read(path) if path.is_file() else []
 valid=[];used=set()
 for number,e in enumerate(scripts,1):
  if e['id'] not in byid:continue
  assert e['id'] not in used and 0<len(e['title'])<=70, e['title']
  used.add(e['id'])
  assert e.get('terms') and all(k in ''.join(v for v,s in e['parts']) and v.strip() for k,v in e['terms'].items()),e['title']
  for k,v in e.get('refs',{}).items():
   assert k.strip() and urlsplit(v).scheme in ('http','https') and urlsplit(v).hostname
  assert 2<=len(e['parts'])<=8 and all(len(p)==2 and all(isinstance(v,str) and v.strip() for v in p) for p in e['parts'])
  valid.append(dict(e,number=number))
 return valid
def scripts_md(data):
 index={r['id']:r for r in data}
 lines=['# 骗局实录 · 口播稿与画面建议','','每期约一分钟。录音只读口播。画面都是拍摄建议，情景示意请在画面上标明，别展示真实账号、二维码、验证码或受害人的脸。','']
 for e in episodes(data):
  r=index[e['id']]
  lines.extend([f"## 第{e['number']:02d}期　{e['title']}",'','### 口播稿',''])
  for v,s in e['parts']:lines.extend([v,''])
  lines.extend(['### 画面建议',''])
  lines.extend(f'{j}. {s}' for j,(v,s) in enumerate(e['parts'],1))
  lines.extend(['','### 名词解释 · 可做字幕',''])
  lines.extend(f'- **{t}**　{meaning}' for t,meaning in e['terms'].items())
  lines.extend(['',f"核对原文　[{r['src']}]({original(r)})　文中查找「{r['anchor']}」",''])
  for title,url in e.get('refs',{}).items():lines.extend([f"补充说明　[{title}]({url})",''])
 return '\n'.join(lines)
def terms_md(data):
 index={r['id']:r for r in data};items={}
 for e in episodes(data):
  for k,v in e['terms'].items():items.setdefault(k,[]).append((v,e))
 lines=['# 反诈词表','',f'共 {len(items)} 个词。按拼音大致排序，搜词可用 ⌘ F 或 Ctrl F。解释放在对应事件里读，点击期名可查原文。','']
 for k in sorted(items,key=lambda s:s.encode('gb2312','replace')):
  lines.extend(['## '+k,''])
  for v,e in items[k]:
   r=index[e['id']]
   lines.extend([v,'',f"第 {e['number']:02d} 期　[{e['title']}]({original(r)})",''])
 return '\n'.join(lines)
def build(data,root=ROOT):
 if str(ROOT/'scripts') not in sys.path:sys.path.insert(0,str(ROOT/'scripts'))
 from topics import classify
 data=[enrich(x) for x in data];report=validate(data)
 classify(data)
 report['小类选项']=len(set(x['topic'] for x in data))
 report['其他待细分']=sum(x['topic'].startswith('其他·') for x in data)
 web=[dict(x,link=original(x)) for x in data]
 template=(root/'assets'/'page.html').read_text(encoding='utf8')
 payload=dump(dict(rows=web,groups=[*GROUPS,'其他案例'],episodes=episodes(data,root))).replace('<','\\u003c').replace('&','\\u0026')
 assert template.count('@@DATABASE@@')==1
 template=template.replace('@@TOPIC_ALIASES@@',dump(read(root/'assets'/'topic-aliases.json')).replace('<',r'\u003c'))
 atomic(root/'assets'/'cases.json',dump(data)+'\n')
 atomic(root/'index.html',template.replace('@@DATABASE@@',payload))
 return report
AUTHOR_NOTICE = '《骗局实录》原作者 觉哥yyds｜抖音、小红书、B站\n仅供非商业使用。未经书面授权，禁止用于盈利。违者必依法追究。\n许可范围与旧版说明见 https://github.com/juege-osh/china-scam-atlas/blob/master/LICENSE'

def export(data,d):
 d=Path(d);d.mkdir(parents=True,exist_ok=True)
 atomic(d/'觉哥yyds-署名与使用许可.txt',AUTHOR_NOTICE+'\n\n'+(ROOT/'LICENSE').read_text(encoding='utf8')+'\n'+(ROOT/'LICENSE-MIT.txt').read_text(encoding='utf8'))
 if episodes(data):
  atomic(d/'反诈口播稿与画面建议.md',scripts_md(data)+'\n\n'+AUTHOR_NOTICE+'\n')
  atomic(d/'反诈词表.md',terms_md(data)+'\n\n'+AUTHOR_NOTICE+'\n')
 if any(r.get('method') for r in data):
  out=['# 骗术索引','','每种手法选一件公开案例。按场景归类，点击案例名称看原文。','']
  for g in [*GROUPS,'其他案例']:
   sub=[r for r in data if r.get('method') and r['group']==g]
   if not sub:continue
   out.extend(['## '+g,''])
   for r in sub:out.extend(['- **'+r['method']+'**　['+r['title']+']('+original(r)+')'])
   out.append('')
  atomic(d/'骗术索引.md','\n'.join(out)+'\n\n'+AUTHOR_NOTICE+'\n')
 flat=[{'案例名称':r['title'],'具体经过':r['desc'],'来源链接':original(r)} for r in data]
 atomic(d/'骗局实录.json',json.dumps(flat,ensure_ascii=False,indent=1)+'\n')
 with (d/'骗局实录.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(flat[0]);w.writerows([[("'"+v if v.startswith(('=','+','-','@')) else v) for v in x.values()] for x in flat])
 db=d/'骗局实录.sqlite';t=d/'临时.sqlite'
 with sqlite3.connect(t) as c:
  c.executescript('drop table if exists cases;create table cases (案例名称 TEXT UNIQUE,具体经过 TEXT,来源链接 TEXT);')
  c.executemany('insert into cases values(?,?,?)',[tuple(x.values()) for x in flat])
  c.execute('CREATE TABLE IF NOT EXISTS attribution(notice TEXT)')
  c.execute('DELETE FROM attribution')
  c.execute('INSERT INTO attribution VALUES(?)',(AUTHOR_NOTICE,))
  assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
 c.close();os.replace(t,db)
def main():
 p=argparse.ArgumentParser();p.add_argument('action',choices=['check','build','find','export','append','script','terms','methods','topics','similar']);p.add_argument('arg',nargs='?',default='');p.add_argument('--limit',type=int,default=10);p.add_argument('--topic',action='append',default=[],help='小类全名，可重复传入');p.add_argument('--group',help='限定场景');a=p.parse_args()
 data=read(DATA)
 if a.limit<1:p.error('条数必须大于零')
 if (a.topic or a.group) and a.action not in ('topics','find','methods','similar'):p.error('该操作不接受筛选参数')
 if a.action in ('topics','find','methods','similar'):
  query=make_query(data,a.arg)
  names={r['topic'] for r in data}
  if a.group and a.group not in {r['group'] for r in data}:p.error('查不到指定场景')
  for t in a.topic:
   if t not in names:p.error('查不到小类「'+t+'」，请用 topics 查名称')
  data=[r for r in data if (not a.group or r['group']==a.group) and (not a.topic or r['topic'] in a.topic)]
 if a.action=='topics':
  counts=Counter(r['topic'] for r in data)
  items=[(t,n) for t,n in counts.most_common() if all(w in topic_text(t) or all(k in topic_text(t) for k in parts) for w,parts,_ in query)]
  print('小类匹配',len(items),'项')
  for name,n in items[:a.limit]:print(f'{name}　{n} 条')
 elif a.action=='similar':
  if not a.arg.strip():p.error('请提供案例编号、标题或简短经历')
  reference=next((r for r in data if a.arg in (r['id'],r['title'])),None)
  if reference is None:
   if re.fullmatch(r'A[0-9a-f]{10}',a.arg):p.error('当前范围内无此编号')
   reference={'title':'','desc':a.arg}
  if reference.get('topic','').startswith('其他·'):reference={'title':reference['title'],'desc':reference['desc'],'id':reference['id']}
  ranked=sorted(similar(data,reference),key=lambda item:-item[0])[:a.limit]
  print('文字相似度按用词重合度计算，不能据此认定同案。')
  for score,r in ranked:print(f"{score:.1%}　{r['topic']}　{r['id']}\n{r['title']}\n{r['desc']}\n{original(r)}\n")
 elif a.action=='methods':
  rows=ranked_cases([r for r in data if r.get('method')],query)
  print('索引匹配',len(rows),'项')
  for r in rows[:a.limit]:print(r['group']+'　'+r['method']+'\n'+r['title']+'\n'+original(r)+'\n')
 elif a.action=='find':
  rows=ranked_cases(data,query)
  print('匹配',len(rows),'条')
  for r in rows[:a.limit]:print(r['title']+'\n'+r['desc']+'\n'+original(r)+'\n')
 elif a.action in ('script','terms'):
  idx={r['id']:r for r in data}
  q=norm(a.arg)
  for e in episodes(data):
   row=idx[e['id']]
   if a.action=='terms':
    for term,v in e['terms'].items():
     if q in norm(term+v):print('第%02d期'%e['number'],term,v)
    continue
   if q.isdecimal() and len(q)<=3:
    if int(q)!=e['number']:continue
   elif q not in norm(e['title']+row['title']+row['id']+row['tags']+''.join(p[0] for p in e['parts'])):continue
   print('第%02d期'%e['number'],e['title'])
   if q:
    print('\n口播稿\n'+'\n\n'.join(p[0] for p in e['parts']))
    print('\n画面建议')
    for i,(_,s) in enumerate(e['parts'],1):print(i,s)
    print('\n名词解释')
    for term,v in e['terms'].items():print(term,v)
    print('\n'+row['src'],original(row),*e.get('refs',{}).values(),sep='\n')
   a.limit-=1
   if a.limit<=0:break
 elif a.action=='export':
  if not a.arg:p.error('请提供导出目录')
  validate(data);export(data,a.arg)
 else:
  if a.action=='append':
   new=read(a.arg)
   if not all(r.get('reviewed') for r in new):raise ValueError('须逐条核对后填写 reviewed 日期')
   data.extend(new)
  print(dump(validate(data) if a.action=='check' else build(data)))
if __name__=='__main__':main()
