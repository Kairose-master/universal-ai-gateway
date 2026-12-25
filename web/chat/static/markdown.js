// 라이브 비서 응답용 작은 마크다운 렌더러.
// 문자열 HTML을 해석하지 않는다. 노드는 createElement와 텍스트 노드로만 만든다.
// 지원: 문단, -/* 목록, 1. 번호 목록, ``` 코드 블록, **굵게**, *기울임*, `코드`.
// 링크, 이미지, 헤딩, 표, 원시 HTML은 글자 그대로 둔다.
(function (root) {
  "use strict";

  const ALLOWED_TAGS = Object.freeze(["p", "strong", "em", "code", "pre", "ul", "ol", "li", "br"]);

  const BULLET = /^\s*[-*]\s+(.*)$/;
  const ORDERED = /^\s*\d+\.\s+(.*)$/;
  const FENCE = /^\s*```/;

  function parseInline(text) {
    const out = [];
    let plain = "";
    let i = 0;
    const flush = () => {
      if (plain) {
        out.push({ type: "text", text: plain });
        plain = "";
      }
    };
    while (i < text.length) {
      const ch = text[i];
      if (ch === "`") {
        const end = text.indexOf("`", i + 1);
        if (end > i + 1) {
          flush();
          out.push({ type: "code", text: text.slice(i + 1, end) });
          i = end + 1;
          continue;
        }
      } else if (text.startsWith("**", i)) {
        const end = text.indexOf("**", i + 2);
        if (end > i + 2) {
          flush();
          out.push({ type: "strong", children: parseInline(text.slice(i + 2, end)) });
          i = end + 2;
          continue;
        }
        plain += "**";
        i += 2;
        continue;
      } else if (ch === "*") {
        const end = findSingleStar(text, i + 1);
        if (end > i + 1 && text[i + 1] !== " ") {
          flush();
          out.push({ type: "em", children: parseInline(text.slice(i + 1, end)) });
          i = end + 1;
          continue;
        }
      }
      plain += ch;
      i += 1;
    }
    flush();
    return out;
  }

  function findSingleStar(text, from) {
    for (let j = from; j < text.length; j += 1) {
      if (text[j] !== "*") continue;
      if (text[j + 1] === "*") {
        j += 1;
        continue;
      }
      return j;
    }
    return -1;
  }

  function parseMarkdown(input) {
    const lines = String(input == null ? "" : input).split(/\r?\n/);
    const blocks = [];
    let para = null;
    let list = null;
    const close = () => {
      para = null;
      list = null;
    };
    for (let i = 0; i < lines.length; i += 1) {
      const line = lines[i];
      if (FENCE.test(line)) {
        let end = i + 1;
        while (end < lines.length && !FENCE.test(lines[end])) end += 1;
        if (end < lines.length) {
          close();
          blocks.push({ type: "code_block", text: lines.slice(i + 1, end).join("\n") });
          i = end;
          continue;
        }
      }
      if (!line.trim()) {
        close();
        continue;
      }
      const bullet = BULLET.exec(line);
      const ordered = bullet ? null : ORDERED.exec(line);
      if (bullet || ordered) {
        const isOrdered = Boolean(ordered);
        if (!list || list.ordered !== isOrdered) {
          para = null;
          list = { type: "list", ordered: isOrdered, items: [] };
          blocks.push(list);
        }
        list.items.push(parseInline((bullet || ordered)[1]));
        continue;
      }
      list = null;
      if (!para) {
        para = { type: "paragraph", lines: [] };
        blocks.push(para);
      }
      para.lines.push(parseInline(line));
    }
    return blocks;
  }

  function el(tag) {
    if (!ALLOWED_TAGS.includes(tag)) {
      throw new Error("tag not allowed: " + tag);
    }
    return root.document.createElement(tag);
  }

  function appendInline(parent, tokens) {
    for (const token of tokens) {
      if (token.type === "text") {
        parent.append(root.document.createTextNode(token.text));
      } else if (token.type === "code") {
        const code = el("code");
        code.textContent = token.text;
        parent.append(code);
      } else if (token.type === "strong" || token.type === "em") {
        const node = el(token.type);
        appendInline(node, token.children);
        parent.append(node);
      }
    }
  }

  function renderMarkdown(text) {
    const fragment = root.document.createDocumentFragment();
    for (const block of parseMarkdown(text)) {
      if (block.type === "paragraph") {
        const p = el("p");
        block.lines.forEach((tokens, index) => {
          if (index > 0) p.append(el("br"));
          appendInline(p, tokens);
        });
        fragment.append(p);
      } else if (block.type === "list") {
        const list = el(block.ordered ? "ol" : "ul");
        for (const item of block.items) {
          const li = el("li");
          appendInline(li, item);
          list.append(li);
        }
        fragment.append(list);
      } else if (block.type === "code_block") {
        const pre = el("pre");
        const code = el("code");
        code.textContent = block.text;
        pre.append(code);
        fragment.append(pre);
      }
    }
    return fragment;
  }

  const api = { ALLOWED_TAGS, parseInline, parseMarkdown, renderMarkdown };
  if (typeof module === "object" && module.exports) {
    module.exports = api;
  } else {
    root.renderMarkdown = renderMarkdown;
  }
})(typeof window !== "undefined" ? window : globalThis);
