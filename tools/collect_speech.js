// Lists every sentence Pip can say, so tools/make_audio.py can record it.
// Usage: node collect_speech.js http://localhost:8765/ out.json
// Runs inside the app page and uses the app's own sentences() and clipId(),
// so the clip names always match what the app looks up.
const { chromium } = require('playwright');
const fs = require('fs');
(async () => {
  const [url, out] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage();
  await p.goto(url, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(800);
  const list = await p.evaluate(() => {
    const raw = []; const add = (t, lang = "en-US") => { if (t) raw.push([String(t), lang]); };
    ["Remember this one? Let's see.", "Okay, let's try this one again. I bet you've got it now."].forEach(x => add(x));
    [...PRAISE_SOLO, ...PRAISE_HELP, ...NOT_YET].forEach(x => add(x));
    ["And you earned a sticker for not giving up!", "You remembered! That's a sticker for you.", "Give it another try. I know you can do this.",
     "Let's try the hint button together.", "Tap Next when you're ready, and then we can talk about the next one.",
     "I'm listening! Tell me your answer, or tell me what's tricky.", "What do you need?",
     "Très bien! I love hearing you say it out loud. That really helps you remember. Here's a sticker!",
     "Your sticker book is empty. You earn stickers by trying hard and not giving up!",
     "Great work today, Finn! That's a perfect place to stop. Your brain did lots of thinking. You earned a sticker for your practice. Go tell a grown-up one thing you learned!",
     "You did it, Finn! You worked really hard today, and you earned a sticker. Go tell a grown-up one thing you learned!",
     "Great work! That's a perfect place to stop. Tell a grown-up one thing you learned today.",
     "You worked hard. Tell a grown-up one thing you learned today.",
     "Hi Finn! What is 8 plus 5? Can you make a 10 first?"].forEach(x => add(x));
    add("Le chat est bleu. Le poisson est jaune.", "fr-FR");
    ["not sure", "just knew", "other"].forEach(o => add(explainReply(o)));
    for (let n = 1; n <= 300; n++) add(`You have ${n} sticker${n === 1 ? "" : "s"}! You earn them by trying hard and not giving up.`);
    ["for finishing your practice", "for not giving up", "for remembering an old one", "for saying French out loud"].forEach(r => add("You got this one " + r + "."));
    for (const L of allLessons()) {
      const ll = L.subject === "french" ? "fr-FR" : "en-US";
      add(SUBJ[L.subject].name + ". " + L.title, ll);
      for (const it of L.items) {
        add(it.say || it.text); add(it.text);
        (it.hints || []).forEach(x => add(x)); add(it.worked);
        if (it.explain) { add(it.explain.q); it.explain.options.forEach(o => add(explainReply(o))); }
        if (it.listen) add(it.listen.say, it.listen.lang || ll);
        (it.options || []).forEach(o => add(o.say, o.lang || "en-US"));
        (it.sounds || []).forEach(s => add(s.say, "en-US"));
        if (it.sentence) it.sentence.split(" ").forEach(w => add(w.replace(/[.,!?]/g, ""), "en-US"));
        if (it.type === "build") { add(it.word, it.lang || "en-US"); (it.tiles || []).forEach(c => add(c, it.lang || "en-US")); }
        let ans = it.type === "number" ? String(answerOf(it)) : it.type === "build" ? it.word : it.type === "choice" ? (it.options[it.answer].label || it.options[it.answer].say || "this one") : null;
        if (ans && it.type === "build" && it.lang === "fr-FR") ans = "«" + ans + "»";
        if (ans && it.type === "choice" && it.options[it.answer].lang === "fr-FR" && it.options[it.answer].say) ans = "«" + it.options[it.answer].say + "»";
        if (ans) add(`It's ${ans}. That one's tricky! Don't worry, we'll come back to it in a little bit.`);
      }
    }
    const seen = new Map();
    for (const [t, lang] of raw) for (const s of sentences(forEar(t))) { const id = clipId(lang, s); if (!seen.has(id)) seen.set(id, { id, lang: lang.slice(0, 2), s }); }
    return [...seen.values()];
  });
  fs.writeFileSync(out, JSON.stringify(list, null, 1));
  console.log(list.length + " sentences");
  await b.close();
})();
