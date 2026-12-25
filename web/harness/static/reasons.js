/* 규격 §3 사유 코드의 한국어 한 줄. 화면은 이 표의 글자만 쓴다. */
(function (factory) {
  "use strict";

  var api = factory();
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    globalThis.HarnessReasons = api;
  }
})(function () {
  "use strict";

  var TEXT = {
    waiting_confirm: "주인 확인을 기다림",
    missing_owner_signature: "주인 서명이 없어 거부",
    not_your_confirmation: "다른 주인의 확인 차례라 거부",
    no_write_down: "더 낮은 등급에는 쓸 수 없어 거부",
    not_owner: "주인이 아니라 거부",
  };

  /* 감사 행의 op, decision, reason이 한 단계에만 대응할 때의 단계 번호. */
  var STEP = {
    "meetup.propose|allow|ok": 13,
    "meetup.propose|deny|missing_owner_signature": 15,
    "private.read|allow|ok": 16,
    "memory.write|deny|no_write_down": 17,
    "meetup.propose|deny|no_write_down": 18,
  };

  function text(code) {
    return Object.prototype.hasOwnProperty.call(TEXT, code) ? TEXT[code] : "";
  }

  function stepOf(op, decision, reason) {
    var key = String(op) + "|" + String(decision) + "|" + String(reason);
    return Object.prototype.hasOwnProperty.call(STEP, key) ? STEP[key] : null;
  }

  /* 화면은 한국어 설명을 먼저 읽고 코드 문자열은 보조로 둔다. */
  var LEAD = "ko";

  return { TEXT: TEXT, STEP: STEP, LEAD: LEAD, text: text, stepOf: stepOf };
});
