(function (global) {
  'use strict';

  var BOUNDARY = /^\s*(?:$|[，。！？、；,.!?;]|开会|检查|参加|办事|见|取|拿|接|买|吃|找|汇合|集合|报到|上班|上课|办理|等|参观|采访|旅行|旅游|出差|签到|坐车|换乘|体检|就医|做|游玩|看望|拍照|逛|赶飞机|入住|学习|工作|存包|存东西|放东西|寄快递|寄件|送东西|发传单|上车|下车|乘车|候车|进站|出站|坐高铁|坐地铁|值机|转机|登机|送机|送人)/;
  var ALTERNATIVE = /^\s*(?:或(?:者)?|还是|以及|再去|和|等(?:地|地方)|到(?=[\u3400-\u9fff]))/;
  var DIVISION_END = /(?:自治区|自治州|地区|盟|省|市|区|县|旗|镇|乡|街道)$/;
  var VILLAGE_END = /(?:村|社区)$/;
  var HOME = /^(?:[\p{Script=Han}A-Za-z0-9·]{1,20}的家|[我你他她咱]家|家里|家门口)(?:门口)?$/u;
  var RESIDENCE = /^[\p{Script=Han}A-Za-z0-9· -]{0,20}(?:小区|住宅区|家属院|公寓)(?:[东南西北]门|门口)?$/u;
  var PICKUP = /^[\p{Script=Han}A-Za-z0-9· -]{0,20}(?:菜鸟驿站|丰巢(?:快递柜|柜)|快递(?:驿站|代收点|存放点|暂存点|服务点|取件点|柜)|取件点|智能(?:储物柜|寄存柜|柜)|储物柜|自助寄存柜|寄存点)(?:\s*[A-Za-z0-9一二三四五六七八九十]+号(?:柜|格)?)?$/u;

  function isLifePlace(word) {
    if (/^(?:去|到|在|请|把|拿|取|接|找|维修|修理|购买|安装|联系|看看|查看|经过|路过|我想|我们)/.test(word) ||
        /(?:或|还是|以及|再去|然后|(?:小区|驿站|存放点|柜|的家)和)/.test(word)) return false;
    return HOME.test(word) || RESIDENCE.test(word) || PICKUP.test(word);
  }

  function contains(buckets, name) {
    var bucket = buckets && buckets[name[0]];
    return typeof bucket === 'string' && bucket.indexOf('|' + name + '|') !== -1;
  }

  function isTransportPlace(word) {
    var names = global.TodoTransportNames || {};
    var metro = global.TodoTransportMetro || {};
    if (word.endsWith('站')) return contains(names.rail, word) || contains(metro.stations, word);
    if (/(?:机场|空港)$/.test(word)) return contains(names.airports, word) || contains(metro.airports, word);
    return false;
  }

  function matchAt(input, dictionary, local, onlyLife) {
    var matches = input.match(/^[^，。！？、；,.!?;]{2,24}/);
    var limit = matches ? matches[0].length : 0;
    for (var size = limit; size >= 2; size--) {
      var word = input.slice(0, size).trimEnd();
      if (word.length < 2) break;
      if ((isTransportPlace(word) || isLifePlace(word)) &&
          (ALTERNATIVE.test(input.slice(word.length)) || BOUNDARY.test(input.slice(word.length)))) return word;
      if (!onlyLife && (local.has(word) || contains(dictionary.core, word) ||
          (VILLAGE_END.test(word) && contains(dictionary.villages, word)))) return word;
    }
    return '';
  }

  function hasOtherPlace(rest, dictionary, personal) {
    if (ALTERNATIVE.test(rest)) return true;
    var list = /^\s*[、，,/／]\s*/.exec(rest);
    if (!list) return false;
    var following = rest.slice(list[0].length);
    var nextPlace = matchAt(following, dictionary, personal);
    return !!nextPlace && BOUNDARY.test(following.slice(nextPlace.length));
  }

  function extract(input, personalNames) {
    var text = String(input || '').normalize('NFKC');
    var dictionary = global.TodoPlaceLexicon || {};
    var personal = new Set((personalNames || []).map(function (name) { return name.normalize('NFKC'); }));
    var cues = /(?:地点\s*(?:是|为|[:：])|前往|到达|抵达|去|到|在)\s*/g;
    var places = new Set();
    var cue;
    while ((cue = cues.exec(text)) !== null) {
      if (cue[0].trim() === '到' && /[看听想遇提收得说找]/.test(text.charAt(cue.index - 1))) continue;
      var start = cues.lastIndex;
      var rest = text.slice(start);
      var place = matchAt(rest, dictionary, personal);
      if (!place) continue;
      rest = rest.slice(place.length);
      for (var level = 1; level < 5 && DIVISION_END.test(place) && !isLifePlace(place) && !ALTERNATIVE.test(rest); level++) {
        var part = matchAt(rest.trimStart(), dictionary, personal);
        if (!part) break;
        var gap = rest.length - rest.trimStart().length;
        place += rest.slice(0, gap) + part;
        rest = rest.slice(gap + part.length);
      }
      if (hasOtherPlace(rest, dictionary, personal)) return '';
      if (!BOUNDARY.test(rest)) continue;
      cues.lastIndex = start + place.length;
      places.add(place);
      if (places.size > 1) return '';
    }
    // Preserve the spoken label. A shared name carries no inferred city or coordinates.
    if (places.size === 1) return places.values().next().value;
    var opening = text.trimStart();
    var standalone = matchAt(opening, dictionary, personal, true);
    return standalone && !hasOtherPlace(opening.slice(standalone.length), dictionary, personal) ? standalone : '';
  }

  global.TodoPlaceExtraction = { extract: extract };
})(window);
