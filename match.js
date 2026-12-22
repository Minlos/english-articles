"use strict";

function compare(records) {
  const keys = [...new Set(records.flatMap(row => Object.keys(row.covariates || {})))];
  const features = keys.flatMap(key => {
    const values = records.map(row => row.covariates?.[key] ?? "(missing)");
    if (values.every(Number.isFinite)) {
      const average = mean(values);
      const scale = Math.sqrt(mean(values.map(value => (value - average) ** 2)));
      return scale ? [{ label: key, values: values.map(value => (value - average) / scale) }] : [];
    }
    return [...new Set(values.map(String))].map(category => ({
      label: key + " · " + category, values: values.map(value => Number(String(value) === category))
    }));
  });
  const matrix = records.map((_, i) => [1, ...features.map(feature => feature.values[i])]);
  const weights = matrix[0].map(() => 0);
  const female = records.map(row => Number(row.group === "F"));
  function logits() {
    return matrix.map(row => row.reduce((sum, value, j) => sum + value * weights[j], 0));
  }
  for (let iteration = 0; iteration < 240; iteration++) {
    const errors = logits().map((value, i) => 1 / (1 + Math.exp(-value)) - female[i]);
    weights.forEach((weight, j) => {
      const gradient = matrix.reduce((sum, row, i) => sum + row[j] * errors[i], 0) / records.length;
      weights[j] -= 0.2 * (gradient + (j ? 0.02 * weight : 0));
    });
  }
  const scores = logits();
  const average = mean(scores);
  const caliper = 0.2 * Math.sqrt(mean(scores.map(value => (value - average) ** 2)));
  const groups = new Map();
  records.forEach((row, i) => {
    const context = row.matchContext ?? row.context;
    if (!groups.has(context)) groups.set(context, { F: [], M: [] });
    groups.get(context)[row.group].push(i);
  });

  // Greedy closest-first matching within context, with no text reused.
  const pairs = [];
  for (const { F, M } of groups.values()) {
    const candidates = F.flatMap(f => M.map(m => ({ f, m, distance: Math.abs(scores[f] - scores[m]) })))
      .filter(pair => pair.distance <= caliper + 1e-10)
      .sort((a, b) => a.distance - b.distance);
    const used = new Set();
    for (const pair of candidates) {
      if (used.has(pair.f) || used.has(pair.m)) continue;
      used.add(pair.f);
      used.add(pair.m);
      pairs.push(pair);
    }
  }
  const allF = records.flatMap((row, i) => row.group === "F" ? [i] : []);
  const allM = records.flatMap((row, i) => row.group === "M" ? [i] : []);
  const matchedF = pairs.map(pair => pair.f);
  const matchedM = pairs.map(pair => pair.m);
  const balance = features.map(({ label, values }) => {
    const [f, m] = [allF, allM].map(indices => indices.map(i => values[i]));
    const denominator = Math.sqrt((variance(f) + variance(m)) / 2);
    const standardize = difference => denominator ? difference / denominator : difference ? Math.sign(difference) * Infinity : 0;
    return {
      label,
      raw: standardize(mean(f) - mean(m)),
      matched: pairs.length ? standardize(mean(matchedF.map(i => values[i])) - mean(matchedM.map(i => values[i]))) : NaN
    };
  });

  const texts = records.map(row => {
    const tokens = words(row.text);
    const counts = new Map();
    for (let i = 0; i < tokens.length; i++) {
      const phrases = [tokens[i]];
      if (i && !/[.!?\n]/.test(row.text.slice(tokens[i - 1].end, tokens[i].start))) {
        phrases.push({ word: tokens[i - 1].word + " " + tokens[i].word });
      }
      for (const { word } of phrases) counts.set(word, (counts.get(word) || 0) + 1);
    }
    const sentenceLengths = row.text.split(/[.!?]+(?:\s|$)|\n+/).map(sentence => words(sentence).length).filter(Boolean);
    return { counts, length: tokens.length, sentenceLengths };
  });

  return { pairs, balance, texts, allF, allM, matchedF, matchedM, scores };
}

function words(text) {
  return [...text.matchAll(/[\p{L}\p{M}\p{N}]+(?:['’][\p{L}\p{M}\p{N}]+)*/gu)]
    .map(match => ({ word: match[0].toLowerCase().replaceAll("’", "'"), start: match.index, end: match.index + match[0].length }));
}

function mean(values) {
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function variance(values) {
  const average = mean(values);
  return mean(values.map(value => (value - average) ** 2));
}

if (typeof module !== "undefined") module.exports = { compare, words };
