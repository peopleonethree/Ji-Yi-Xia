# 待办地点提取数据

`place-lexicon.js` 用于从语音转写后的文字提取地点标签。查找在本机完成。它保留正文与说出的地点名称。同名地名不推断所属省市、不添加坐标，遇到多个候选目的地时不显示单一地点标签。个人地点词条可以补充内置表，GitHub 纠错词表仍按当前来源设置读取。

住家、小区、菜鸟驿站、快递存放点和储物柜等可按语句中的明确地点格式提取，无需先建词条。标注保留原话，例如「张三的家」或「幸福里小区门口」。提取结果保存在对应本地待办中。

交通点使用独立来源补充。实体同名时保留用户所说的站名或机场名，地点标签不推断路线、具体站台或航站楼。

| 交通数据 | 采样与许可 |
| --- | --- |
| [中国铁路 GTFS](https://github.com/wensimehrp/chinese-railway-gtfs/releases/tag/gtfs-20261124-112841) | 从 2026-11-24 的 `output_gtfs.zip` 只取 `stops.txt` 的车站名称，统一补齐可念出的「站」后缀。原发布为 CC BY 4.0。 |
| [Zouzou 中国交通数据](https://zouzou.app/en/data) | 从 2026-12-04 的注册表提取运营中的地铁站和中国机场名称。保留完整 ODbL 1.0 许可及 OpenStreetMap、Wikidata、Zouzou 署名，在 APK 中以 `assets/js/transport-metro.js` 独立分发。 |
| [Airport Codes](https://github.com/tine-current/airport-codes) 和 [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing) | 选取常用境外机场，以 IATA 代码匹配 Wikidata 条目，取简体中文名和别名，两份来源均为 CC0。 |

重建交通词表时准备 `rail-gtfs.zip`、`metro.json.gz`、Wikidata 的 `airport-zh-*.json` 响应及 `ODbL-1.0.txt`。执行 `python -X utf8 innovation/ui-v2/tools/build-transport-lexicon.py <源数据目录> innovation/ui-v2/data`。

| 数据源 | 下载文件 | 筛选方式 |
| --- | --- | --- |
| [GeoNames，CC BY 4.0](https://download.geonames.org/export/dump/) | `cities15000.zip`、`alternateNamesV2.zip` | 按 GeoNames ID 连接主要城市与中文别名，过滤历史、口语标记及非汉字项。 |
| [modood/Administrative-divisions-of-China，WTFPL](https://github.com/modood/Administrative-divisions-of-China/tree/master/dist) | `pcas-code.json`、`villages.csv` | 取 2023 快照的省、市、区县、乡镇街道，以及具有村或社区后缀的村级名称。去除通用行政占位名，不用于判定现行行政管辖。 |
| [THUOCL，MIT](https://github.com/thunlp/THUOCL) | `THUOCL_diming.txt` | 取包括机场、公园、大学等常用地点后缀的高频专名，过滤泛称。 |

重建时，把以上文件及两个项目的许可证分别保存为 `THUOCL-LICENSE.txt` 和 `divisions-LICENSE.txt`，放在同一个源数据目录。从项目根目录执行以下命令，随后正常构建 UI。生成文件包含署名和许可文本。

```powershell
python -X utf8 innovation/ui-v2/tools/build-place-lexicon.py <源数据目录> innovation/ui-v2/data/place-lexicon.js
node innovation/ui-v2/build.mjs
```
