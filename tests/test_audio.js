// Tests de static/audio.js: «siguiente» se convierte en la etiqueta NextAction configurada (node tests/test_audio.js).
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const script = fs.readFileSync("static/audio.js", "utf8");

function dictate(text, config) {
  let recognition = null;
  const handlers = {};
  const input = { value: "", form: null, dispatchEvent() {} };
  const status = { textContent: "" };
  const button = { dataset: { inputId: "in", statusId: "st" }, setAttribute() {},
    addEventListener: (type, fn) => { handlers[type] = fn; } };
  const context = {
    GTD_CONFIG: config,
    setTimeout: () => 0, clearTimeout() {},
    Event: class { constructor(type) { this.type = type; } },
    SpeechRecognition: class { constructor() { recognition = this; } start() {} stop() {} },
    document: {
      querySelectorAll: sel => (sel === ".js-audio-dictation-button" ? [button] : []),
      getElementById: id => ({ in: input, st: status }[id]),
    },
  };
  context.window = context;
  vm.runInNewContext(script, context);
  handlers.click();
  const result = [{ transcript: text }];
  result.isFinal = true;
  recognition.onresult({ resultIndex: 0, results: [result] });
  return input.value;
}

assert.equal(dictate("llamar a Juan siguiente", { nextActionTag: "Siguiente" }), "llamar a Juan @Siguiente");
assert.equal(dictate("llamar a Juan siguiente", { nextActionTag: "NA" }), "llamar a Juan @NA");
// Sin configuración se usa el nombre por defecto del rol.
assert.equal(dictate("llamar a Juan siguiente", undefined), "llamar a Juan @NextAction");

console.log("test_audio.js OK");
