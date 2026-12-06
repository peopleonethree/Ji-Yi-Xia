const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const { test } = require('node:test');
const vm = require('node:vm');

const root = path.join(__dirname, '..');
const window = {};
const sandbox = vm.createContext({ window });
for (const file of ['data/place-lexicon.js', 'data/transport-names.js', 'data/transport-metro.js', 'patches/place-extraction.js']) {
  vm.runInContext(readFileSync(path.join(root, file), 'utf8'), sandbox);
}
const { extract } = window.TodoPlaceExtraction;

test('extracts Chinese divisions, a village, points of interest and overseas Chinese names offline', () => {
  for (const [text, place] of [
    ['明天下午三点去青岛开会', '青岛'],
    ['在山东省青岛市崂山区办事', '山东省青岛市崂山区'],
    ['去东华门街道检查设备', '东华门街道'],
    ['到多福巷社区办事', '多福巷社区'],
    ['前往北京大学参加活动', '北京大学'],
    ['明天抵达伦敦开会', '伦敦'],
    ['去悉尼旅游', '悉尼']
  ]) assert.equal(extract(text), place, text);
});

test('keeps the spoken name and avoids guessing between alternative destinations', () => {
  assert.equal(extract('去朝阳区开会'), '朝阳区');
  for (const text of [
    '给青岛客户打电话', '看到伦敦最近的消息', '去学校接人', '下午三点开会',
    '去北京或上海开会', '去北京、上海出差', '去北京采访再去上海开会', '去青岛等地办事'
  ]) assert.equal(extract(text), '', text);
});

test('personal names supplement the offline place list', () => {
  assert.equal(extract('去七橙测试站检查设备'), '');
  assert.equal(extract('去七橙测试站检查设备', ['七橙测试站']), '七橙测试站');
});

test('extracts a home, community or pickup place without a dictionary entry', () => {
  for (const [text, place] of [
    ['明天下午三点去张三的家吃饭', '张三的家'],
    ['到我家门口等我', '我家门口'],
    ['去幸福里小区门口取快递', '幸福里小区门口'],
    ['到七橙菜鸟驿站拿快递', '七橙菜鸟驿站'],
    ['去幸福里小区的快递存放点拿包裹', '幸福里小区的快递存放点'],
    ['到东门智能储物柜3号柜存东西', '东门智能储物柜3号柜'],
    ['七橙菜鸟驿站取快递', '七橙菜鸟驿站'],
    ['去丰巢柜取件', '丰巢柜'],
  ]) assert.equal(extract(text), place, text);
});

test('keeps people, parcel objects and competing places from becoming one destination', () => {
  for (const text of [
    '联系张三的家人', '去接张三的家人', '找到快递柜密码', '去维修快递柜',
    '去幸福里小区或阳光小区找朋友', '到张三的家、李四的家取件',
    '去幸福里小区和阳光小区发传单', '七橙菜鸟驿站、东门智能储物柜取件',
  ]) assert.equal(extract(text), '', text);
});

test('extracts railway, metro and airport names without conflating similar locations', () => {
  for (const [text, place] of [
    ['去北京南站乘车', '北京南站'],
    ['去青岛西站接人', '青岛西站'],
    ['到济南西站候车', '济南西站'],
    ['上海虹桥站下车', '上海虹桥站'],
    ['去上海虹桥机场值机', '上海虹桥机场'],
    ['去五四广场站换乘', '五四广场站'],
    ['到西直门站进站', '西直门站'],
    ['到北京大兴国际机场登机', '北京大兴国际机场'],
    ['去胶东机场接机', '胶东机场'],
    ['到伦敦希思罗机场转机', '伦敦希思罗机场'],
  ]) assert.equal(extract(text), place, text);
  assert.equal(extract('去青岛西站或五四广场站接人'), '');
  assert.equal(extract('查看北京南站的列车时刻'), '');
});
