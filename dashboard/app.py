"""LagLens • local glass dashboard. Run with python -m streamlit run dashboard/app.py."""
import json
import math
from pathlib import Path

import streamlit as st

from laglens.export import flatten
from laglens.profiles import PROFILES
from laglens.recommend import evaluate


def read_batch(folder):
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    rows = []
    seen = set()
    for item in plan["schedule"]:
        n = item["trial"]
        if type(n) is not int or n < 1 or n in seen:
            raise ValueError("Check the trial numbers in plan.json.")
        seen.add(n)
        file = folder / f"trial_{n:02d}.json"
        if not file.is_file():
            raise ValueError(f"Missing {file.name}. Select a completed batch.")
        rows.append(flatten(item, json.loads(file.read_text(encoding="utf-8"))))
    return rows


def model(raw, state):
    folders = {p.parent.name: p.parent for p in sorted(raw.glob("batch_*/plan.json"), reverse=True)}
    selected = state.get("batch")
    if selected not in folders:
        selected = next(iter(folders), None)
    payload = dict(batch=selected, batches=list(folders), profiles=PROFILES,
                   initial=state.get("profile", "balanced"), notice=state.pop("notice", ""))
    if not selected:
        return dict(payload, error="No batch found. Save a completed batch under data/raw and refresh.")
    try:
        rows = read_batch(folders[selected])
        reports = {p: evaluate(rows, p, **state.get("custom", {}).get(p, {}))
                   for p in PROFILES}
        payload.update(rows=rows, reports=reports)
        json.dumps(payload, allow_nan=False)
    except (OSError, TypeError, KeyError, AttributeError, ArithmeticError, ValueError) as exc:
        return dict(payload, error=f"Cannot open this batch. {exc}", rows=[], reports={})
    return payload


def update(state, event):
    if not isinstance(event, dict):
        return
    profile = event.get("profile")
    if profile not in PROFILES:
        return
    state["profile"] = profile
    if isinstance(event.get("batch"), str):
        state["batch"] = event["batch"]
    if "values" in event:
        values = event["values"]
        if (not isinstance(values, dict) or values.keys() != PROFILES[profile].keys()
                or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0
                       for v in values.values()) or values["loaded_missed_pct"] > 100):
            state["notice"] = "Check the limits and try again."
            return
        state.setdefault("custom", {})[profile] = values


CSS = r'''
#lens {
  --ink: #f7f8ff;
  --dim: #b5b8cb;
  --faint: #969bb4;
  --edge: #ffffff1c;
  --pass: #66eac2;
  --fail: #ff997f;
  color: var(--ink);
  font:
    14px/1.45 -apple-system,
    BlinkMacSystemFont,
    "Inter",
    "Segoe UI",
    Arial,
    sans-serif;
  font-variant-numeric: tabular-nums;
  color-scheme: dark;
  min-height: 100vh;
  background:
    radial-gradient(ellipse at 85% 0%, rgba(var(--tone), 0.23), transparent 54%),
    radial-gradient(ellipse at 14% 50%, rgba(var(--tone), 0.09), transparent 55%), #090b12;
}
* {
  box-sizing: border-box;
}
button,
select,
input {
  font: inherit;
  color: inherit;
}
button,
select {
  cursor: pointer;
}
button {
  padding: 0;
  background: none;
  border: 0;
  transition: 0.18s ease;
}
button:focus-visible,
select:focus-visible,
input:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 3px;
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
button:not(:disabled):hover {
  filter: brightness(1.18);
}
svg {
  display: block;
  flex-shrink: 0;
}
h1,
h2,
h3,
p {
  margin: 0;
}
h1 {
  font-size: clamp(23px, 2vw, 32px);
  letter-spacing: -0.045em;
  line-height: 1.18;
}
h2 {
  font-size: 18px;
  letter-spacing: -0.035em;
}
h3 {
  font-size: 15px;
}
small,
.sub {
  font-size: 12px;
  color: var(--dim);
}
.line,
.brand,
.nav,
.actions,
.icon,
.tag,
.seg,
.spread,
.legend,
.field,
.input,
.mini,
.track,
.section {
  display: flex;
  align-items: center;
  gap: 9px;
}
.spread,
.field,
.section {
  justify-content: space-between;
}
.shell {
  display: grid;
  grid-template-columns: 242px minmax(0, 1fr);
  max-width: 1760px;
  margin: auto;
}
aside {
  background: linear-gradient(170deg, #ffffff08, #ffffff01), #11121e88;
  border-right: 1px solid var(--edge);
  backdrop-filter: blur(30px);
  -webkit-backdrop-filter: blur(30px);
  padding: 29px 18px 20px;
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  gap: 25px;
}
.brand {
  font-size: 23px;
  font-weight: 700;
  letter-spacing: -1px;
  padding-left: 7px;
  gap: 12px;
}
.logo,
.icon {
  display: grid;
  place-items: center;
  box-shadow:
    0 4px 11px #0003,
    inset 0 1px 1px #ffffff63,
    inset 0 -2px 3px #0002;
}
.logo {
  width: 39px;
  height: 39px;
  border-radius: 12px;
  background: linear-gradient(145deg, var(--accent), var(--base));
  color: white;
}
.eyebrow {
  font-size: 10.5px;
  font-weight: 650;
  color: var(--faint);
  letter-spacing: 0.14em;
  text-transform: uppercase;
}
.navbox .eyebrow {
  margin: 6px 9px 12px;
}
.nav {
  width: 100%;
  gap: 12px;
  padding: 10px;
  margin: 3px 0;
  border: 1px solid transparent;
  border-radius: 15px;
  text-align: left;
  font-size: 14px;
  font-weight: 570;
  color: #dfe2ee;
}
.icon {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  color: white;
  background: linear-gradient(145deg, var(--light), var(--deep));
}
.nav[aria-pressed="true"] {
  background: linear-gradient(110deg, rgba(var(--tone), 0.27), rgba(var(--tone), 0.09));
  border-color: rgba(var(--tone), 0.42);
  box-shadow:
    inset 0 1px #ffffff0c,
    0 4px 16px #0001;
  color: white;
}
.nav[aria-pressed="true"] .icon {
  box-shadow:
    0 0 19px rgba(var(--tone), 0.48),
    inset 0 1px 1px #ffffff63;
}
.nav:hover,
.row:hover {
  background: #ffffff0b;
}
.nav .chosen {
  margin-left: auto;
  color: var(--accent);
}
.prefs {
  border-top: 1px solid var(--edge);
  padding: 20px 5px 0;
}
.prefs .line {
  color: #eef0fa;
}
.link {
  font-size: 12px;
  color: var(--accent);
  font-weight: 550;
}
.field {
  margin: 15px 0;
  color: var(--dim);
  font-size: 12px;
  gap: 4px;
}
.input {
  border: 1px solid var(--edge);
  border-radius: 9px;
  background: #05071057;
  gap: 0;
  height: 33px;
}
.input button {
  width: 22px;
  height: 100%;
  color: var(--dim);
  font-size: 16px;
}
.input input {
  width: 44px;
  padding: 0;
  background: none;
  border: none;
  text-align: center;
  font-size: 13px;
  color: white;
  appearance: textfield;
  -moz-appearance: textfield;
}
.input input::-webkit-inner-spin-button {
  appearance: none;
}
.btn,
select {
  border: 1px solid #ffffff22;
  padding: 9px 14px;
  background: linear-gradient(#ffffff0e, #ffffff05), #ffffff04;
  border-radius: 11px;
  box-shadow:
    inset 0 1px #ffffff08,
    0 3px 12px #0001;
  font-size: 13px;
  font-weight: 550;
}
.btn:hover,
.input button:hover {
  background-color: #ffffff12;
}
.btn.go {
  background: rgba(var(--tone), 0.17);
  color: var(--accent);
  border-color: rgba(var(--tone), 0.3);
}
.prefs .btn {
  width: 100%;
  margin: 3px 0 11px;
  justify-content: center;
}
.source {
  margin-top: auto;
  padding: 12px 5px 0;
}
select {
  display: block;
  width: 100%;
  background-color: #171a28;
  text-overflow: ellipsis;
  padding: 9px;
  font-size: 12px;
  margin: 10px 0 8px;
}
option {
  background: #171a28;
}
main {
  padding: 28px clamp(20px, 2.8vw, 48px) 34px;
  min-width: 0;
}
header {
  margin-bottom: 21px;
}
header .sub {
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 7px;
}
.actions {
  flex-wrap: wrap;
}
.actions .btn {
  white-space: nowrap;
}
.card {
  border-radius: 21px;
  border: 1px solid var(--edge);
  box-shadow:
    inset 0 1px 0 #ffffff09,
    0 9px 24px #0002;
  background: linear-gradient(120deg, #ffffff08, transparent 90%), #191b28ad;
  backdrop-filter: blur(26px);
  -webkit-backdrop-filter: blur(26px);
}
.hero {
  position: relative;
  isolation: isolate;
  overflow: hidden;
  padding: 24px 30px;
  min-height: 184px;
  display: flex;
  justify-content: center;
  flex-direction: column;
  background: #131421;
  border-color: rgba(var(--tone), 0.45);
  box-shadow:
    0 12px 38px rgba(var(--tone), 0.06),
    inset 0 1px 0 #ffffff19;
}
.hero .art,
.hero:after {
  position: absolute;
  inset: 0;
  z-index: -2;
  pointer-events: none;
}
.hero .art {
  animation: emerge 0.6s ease-out;
}
.art svg {
  width: 100%;
  height: 100%;
}
.hero:after {
  content: "";
  z-index: -1;
  background:
    linear-gradient(95deg, #10111dfc, rgba(15, 16, 29, 0.89) 23%, transparent 67%),
    linear-gradient(0deg, #09091750, transparent 50%);
}
.tag {
  color: var(--accent);
  font-size: 11px;
  letter-spacing: 0.12em;
  font-weight: 650;
  text-transform: uppercase;
  gap: 7px;
}
.hero .big {
  font-size: clamp(43px, 4.7vw, 69px);
  font-weight: 650;
  letter-spacing: -0.056em;
  line-height: 1.13;
  margin: 8px 0 4px;
}
.big span {
  font-size: 0.41em;
  letter-spacing: -0.03em;
  font-weight: 500;
  color: #f2f1fdcf;
}
.hero .desc {
  color: #e3e4ed;
  font-size: 14px;
}
.hero .desc b {
  color: var(--accent);
}
.hero .motto {
  position: absolute;
  bottom: 17px;
  right: 21px;
  font-size: 12px;
  letter-spacing: 0.02em;
  background: #10101d85;
  border: 1px solid #ffffff2e;
  padding: 6px 12px;
  border-radius: 20px;
  backdrop-filter: blur(18px);
}
@keyframes emerge {
  from {
    transform: scale(1.035);
    opacity: 0.62;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}
@keyframes glint {
  0%,
  100% {
    opacity: 0.35;
  }
  50% {
    opacity: 1;
  }
}
.glint {
  animation: glint 4s ease infinite;
}
.tiles,
.graphrow {
  display: grid;
  gap: 16px;
  margin-top: 16px;
}
.tiles {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.tile {
  padding: 17px 19px 16px;
  transition:
    transform 0.22s,
    border-color 0.22s;
  overflow: hidden;
}
.tile:hover {
  transform: translateY(-2px);
  border-color: rgba(var(--tone), 0.5);
}
.tile .line {
  color: #cbd0e0;
  font-size: 13px;
  font-weight: 500;
  gap: 7px;
}
.tile .line svg,
.section svg,
.accent {
  color: var(--accent);
}
.val {
  font-weight: 600;
  font-size: clamp(23px, 2.05vw, 34px);
  letter-spacing: -0.045em;
  margin: 6px 0 1px;
  white-space: nowrap;
}
.val span {
  font-size: 14px;
  letter-spacing: 0;
  color: var(--dim);
  font-weight: 500;
}
.tile .spread {
  gap: 6px;
  align-items: flex-end;
}
.spark {
  width: 33%;
  max-width: 116px;
  min-width: 0;
  flex-shrink: 1;
}
.graphrow {
  grid-template-columns: minmax(0, 1fr) minmax(290px, 30%);
}
.chart,
.detail,
.matrix {
  padding: 20px;
  min-width: 0;
}
.seg {
  padding: 3px;
  border: 1px solid var(--edge);
  border-radius: 11px;
  background: #090a136b;
  gap: 2px;
}
.seg button {
  color: var(--dim);
  font-size: 12px;
  padding: 6px 12px;
  border-radius: 8px;
  font-weight: 550;
}
.seg button[aria-pressed="true"] {
  background: rgba(var(--tone), 0.26);
  box-shadow: inset 0 1px 1px #ffffff24;
  color: var(--accent);
}
.legend {
  font-size: 11px;
  font-weight: 500;
  color: var(--dim);
  margin: 14px 0 6px;
  gap: 13px;
  flex-wrap: wrap;
}
.legend i {
  width: 9px;
  height: 9px;
  border-radius: 3px;
  background: var(--accent);
}
.legend .line {
  gap: 6px;
}
.legend .dot {
  border-radius: 100%;
  background: #e1e6fe;
  width: 6px;
  height: 6px;
}
.legend .dash {
  width: 15px;
  height: 0;
  border-top: 2px dashed #ffa688;
}
.plot {
  position: relative;
}
.plot svg {
  overflow: visible;
  width: 100%;
}
.pick {
  position: absolute;
  top: 0;
  bottom: 0;
  border-radius: 9px;
  z-index: 1;
}
.pick:hover {
  background: rgba(var(--tone), 0.09);
}
.tip {
  pointer-events: none;
  position: absolute;
  z-index: 3;
  background: #10111af5;
  box-shadow: 0 9px 28px #0006;
  border: 1px solid #ffffff28;
  border-radius: 12px;
  padding: 10px 13px;
  font-size: 12px;
  top: 7px;
  min-width: 146px;
  line-height: 1.8;
}
.tip[hidden] {
  display: none;
}
.tip .line {
  justify-content: space-between;
}
.tip b {
  color: var(--accent);
}
.detail .sub {
  font-size: 12px;
}
.section {
  flex-wrap: wrap;
  gap: 8px;
}
.chip {
  color: var(--accent);
  font-size: 12px;
  font-weight: 650;
  padding: 4px 10px;
  border-radius: 9px;
  background: rgba(var(--tone), 0.15);
}
.blocks {
  display: grid;
  gap: 9px;
  margin: 14px 0;
}
.blockline {
  background: #0809144a;
  border: 1px solid #ffffff10;
  border-radius: 11px;
  padding: 10px 11px;
  font-size: 12px;
}
.blockline b {
  font-size: 13px;
  font-weight: 550;
}
.blockline .spread {
  gap: 4px;
}
.pass {
  color: var(--pass);
}
.fail {
  color: var(--fail);
}
.reason {
  color: #d9bcc2;
  line-height: 1.65;
  margin-top: 4px;
  font-size: 11px;
}
.detail .lead {
  margin: 13px 0 2px;
  font-weight: 600;
  font-size: 20px;
  letter-spacing: -0.04em;
}
.detail .lead span {
  font-weight: 400;
  font-size: 12px;
  letter-spacing: 0;
  color: var(--dim);
}
.matrix {
  margin-top: 16px;
}
.scroll {
  overflow: auto;
  margin-top: 13px;
}
table {
  border-collapse: collapse;
  width: 100%;
  font-size: 13px;
  white-space: nowrap;
}
td,
th {
  padding: 11px 12px;
  text-align: right;
  border-bottom: 1px solid #ffffff0f;
}
th {
  font-size: 11px;
  color: var(--dim);
  font-weight: 500;
  background: #161723;
}
td:first-child,
th:first-child {
  text-align: left;
}
tbody tr:last-child td {
  border-bottom: 0;
}
.row.selected {
  background: rgba(var(--tone), 0.12);
}
.row {
  cursor: pointer;
}
.row button {
  font-weight: 600;
}
.row .medal {
  color: var(--accent);
  font-size: 11px;
  margin-left: 8px;
}
footer {
  color: var(--faint);
  font-size: 12px;
  margin: 15px 4px;
}
dialog {
  background: #151624;
  color: #f2f3ff;
  width: min(95vw, 1300px);
  padding: 22px;
  border: 1px solid #ffffff26;
  border-radius: 22px;
  box-shadow: 0 28px 120px #000a;
}
dialog::backdrop {
  background: #03040aca;
  backdrop-filter: blur(10px);
}
dialog .scroll {
  max-height: 66vh;
}
dialog th {
  position: sticky;
  top: 0;
  background: #242538;
}
dialog td:first-child,
dialog th:first-child {
  position: sticky;
  left: 0;
  background: #242538;
}
dialog th:first-child {
  z-index: 2;
}
@media (max-width: 1170px) {
  .shell {
    grid-template-columns: 222px minmax(0, 1fr);
  }
  aside {
    padding-inline: 12px;
  }
  .chart,
  .detail,
  .matrix,
  .tile {
    padding: 15px;
  }
  .graphrow {
    grid-template-columns: minmax(0, 1fr) 270px;
  }
  .spark {
    width: 25%;
  }
}
@media (max-width: 1040px) {
  .graphrow {
    grid-template-columns: 1fr;
  }
  .blocks {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
  .blockline .spread {
    flex-wrap: wrap;
  }
  .actions .btn {
    font-size: 12px;
    padding: 8px;
  }
  .spark {
    display: none;
  }
  .hero .motto {
    display: none;
  }
}
@media (max-width: 890px) {
  .shell {
    display: block;
  }
  aside {
    display: grid;
    grid-template-columns: auto 1fr;
    min-height: 0;
    padding: 16px;
    gap: 14px;
    align-items: center;
    border-right: none;
  }
  .navbox {
    display: flex;
    gap: 4px;
    grid-column: 1/-1;
    grid-row: 2;
  }
  .navbox .eyebrow,
  .nav .chosen {
    display: none;
  }
  .nav {
    justify-content: center;
    gap: 7px;
    padding: 7px;
    font-size: 13px;
  }
  .nav .icon {
    width: 28px;
    height: 28px;
  }
  .prefs {
    grid-column: 1/-1;
    padding: 0;
    border: none;
  }
  .prefs form {
    display: flex;
    flex-wrap: wrap;
    gap: 6px 14px;
    align-items: center;
  }
  .prefs .field {
    margin: 6px 0;
  }
  .prefs .btn {
    width: auto;
    margin: 0;
  }
  .prefs .sub,
  .source .eyebrow,
  .source .sub {
    display: none;
  }
  .source {
    grid-column: 2;
    grid-row: 1;
    min-width: 0;
    margin: 0 0 0 auto;
    padding: 0;
    max-width: 200px;
  }
  main {
    padding: 6px 16px 22px;
  }
  .tiles,
  .graphrow {
    gap: 10px;
    margin-top: 10px;
  }
  .brand {
    padding-left: 0;
  }
}
@media (max-width: 620px) {
  header {
    align-items: flex-start !important;
    flex-direction: column;
    gap: 12px !important;
    margin-bottom: 14px;
  }
  .nav {
    flex-direction: column;
    gap: 4px;
    font-size: 12px;
  }
  .hero {
    padding: 18px;
    min-height: 164px;
  }
  .hero:after {
    background:
      linear-gradient(90deg, #0c0b19df, transparent), linear-gradient(0deg, #0808168a, transparent);
  }
  .hero .desc {
    font-size: 12px;
  }
  .hero .big {
    font-size: 39px;
  }
  .hero .tag {
    font-size: 10px;
  }
  .blocks {
    grid-template-columns: 1fr;
  }
  .tiles {
    gap: 6px;
  }
  .tile {
    padding: 10px;
    border-radius: 15px;
  }
  .tile .line {
    font-size: 11px;
    display: block;
    min-height: 49px;
  }
  .tile .line svg {
    margin-bottom: 5px;
  }
  .tile .sub {
    display: none;
  }
  .val {
    font-size: 19px;
    white-space: normal;
  }
  .val span {
    display: block;
    font-size: 11px;
  }
  .source {
    max-width: 155px;
  }
  .legend {
    gap: 7px;
  }
  .section h2 {
    font-size: 16px;
  }
  .field {
    font-size: 11px;
    flex-direction: column;
    align-items: flex-start;
  }
  .prefs form {
    gap: 6px;
  }
  .chart,
  .detail,
  .matrix {
    padding: 13px;
  }
  .seg button {
    padding: 5px 8px;
  }
  .brand {
    font-size: 19px;
  }
}
@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
    animation: none !important;
  }
}
/* Frosted edges and reflected accent light */
.card:not(.hero) {
  background:
    linear-gradient(
      128deg,
      rgba(255, 255, 255, 0.07),
      rgba(255, 255, 255, 0.019) 54%,
      rgba(var(--tone), 0.04)
    ),
    rgba(18, 20, 33, 0.7);
  border-color: #ffffff1c;
  border-top-color: #ffffff35;
  box-shadow:
    inset 0 1px 0 #ffffff09,
    0 10px 26px #0002;
}
.tile:before {
  content: "";
  position: absolute;
  width: 64%;
  height: 140%;
  top: -12%;
  right: -26%;
  background: radial-gradient(ellipse, rgba(var(--tone), 0.15), transparent 72%);
  pointer-events: none;
}
.tile:hover {
  box-shadow:
    inset 0 1px 0 #ffffff1f,
    0 6px 24px rgba(var(--tone), 0.09);
}
.nav[aria-pressed="true"]:hover {
  background-color: rgba(var(--tone), 0.12);
}
@media (min-width: 1500px) {
  .hero {
    min-height: clamp(197px, 13.5vw, 232px);
  }
}
@media (max-width: 580px) {
  .hero .art {
    right: -114px;
  }
  .hero:after {
    background:
      linear-gradient(90deg, #090a1af7, #0b0b1ba8 46%, transparent),
      linear-gradient(0deg, #080816be, transparent);
  }
}
.compare {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 14px 20px;
  flex-wrap: wrap;
}
.compare .heading {
  flex: 1 1 134px;
}
.comparer {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 8px;
  flex: 4 1 540px;
}
.comparer button {
  border: 1px solid var(--edge);
  border-radius: 12px;
  padding: 10px;
  font-size: 12px;
  background: #090a142e;
}
.comparer button:hover,
.comparer button[aria-pressed="true"] {
  background: #ffffff0a;
  border-color: var(--light);
}
.comparer .line {
  gap: 6px;
}
.comparer svg {
  color: var(--light);
}
@media (max-width: 630px) {
  .comparer {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .compare {
    gap: 8px;
    padding: 12px;
  }
}
'''

JS = r'''
function art(profile) {
  // All scenery is decorative and deterministic.
  let seed = 2407
  const rnd = () => (seed = (48271 * seed) % 2147483647) / 2147483647
  const [sky, horizon, low, glow] = {
    gaming: ["#1a104b", "#d52ca5", "#201146", "#ff65bd"],
    balanced: ["#08163b", "#30bcb4", "#112e4d", "#6effcd"],
    video: ["#301236", "#ff7c62", "#471639", "#ffbf76"],
    bulk: ["#091944", "#166ac7", "#0e2343", "#78d7ff"],
  }[profile]
  const many = (n, fn) => Array.from({ length: n }, (_, i) => fn(i)).join("")
  const path = (d, fill, stroke = "none", op = 1, w = 1) =>
    `<path d="${d}" fill="${fill}" stroke="${stroke}" opacity="${op}" stroke-width="${w}"/>`
  const dot = (x, y, r, c, o = 1) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${c}" opacity="${o}"/>`
  const grad = (id, colors, axis = 'x2="0" y2="1"') =>
    `<linearGradient id="${id}" ${axis}>${colors.map((c, i) => `<stop offset="${i / (colors.length - 1)}" stop-color="${c}"/>`).join("")}</linearGradient>`
  let s = `<svg aria-hidden="true" viewBox="0 0 1100 210" preserveAspectRatio="xMaxYMid slice"><defs>
    ${grad("sky", [sky, horizon, low])}
    ${grad("sun", profile === "video" ? ["#ffeed1", "#ffd281"] : ["#ffda85", "#ff6c9a", "#ff31c2"])}
    ${grad("ground", [low, "#0b0c20"])}
    ${grad("glitter", ["#9feaff", "#46ffd1", "#7265ff"], "")}
    <radialGradient id="halo"><stop stop-color="${glow}" stop-opacity=".86"/><stop offset="1" stop-color="${glow}" stop-opacity="0"/></radialGradient>
    <filter id="soft" x="-20%" y="-90%" width="140%" height="280%"><feGaussianBlur stdDeviation="8"/></filter>
    <pattern id="slice" patternUnits="userSpaceOnUse" width="140" height="140" x="761" y="28">
    <path fill="white" d="M0 0H140V49H0Z M0 51H140V62H0Z M0 65H140V74H0Z M0 78H140V86H0Z M0 91H140V98H0Z M0 104H140V110H0Z M0 117H140V121H0Z"/></pattern>
    <mask id="disc"><circle cx="831" cy="98" r="69" fill="url(#slice)"/></mask></defs>
    <rect width="1100" height="246" fill="url(#sky)"/>`
  s += dot(833, 98, 232, "url(#halo)", 0.57)
  for (let k = 0; k < 2; k++)
    s +=
      `<g ${k ? 'class="glint"' : ""}>` +
      many(120, () => dot(rnd() * 1100, rnd() * 130, 0.2 + rnd() * 0.85, "white", rnd() * 0.85)) +
      "</g>"
  function mountain(base, amplitude, color, i, edge = "none") {
    let y = 0
    return path(
      "M0 220" +
        many(111, (j) => {
          y = y * 0.59 + (0.5 - rnd()) * amplitude * 0.33
          const peak = Math.sin(j * 0.15 + i) + Math.sin(j * 0.31 - i) * 0.45 + Math.sin(j * 0.69) * 0.21
          return `L${j * 10} ${(base + y + peak * amplitude * 0.45).toFixed(1)} `
        }) +
        "V230Z",
      color,
      edge,
      1,
      0.75,
    )
  }
  function water(x, y, base, light) {
    return (
      path(`M0 ${y}H1100V230H0Z`, "url(#ground)", light, 0.94) +
      many(230, () =>
        path(`M${rnd() * 1100} ${y + rnd() * 90}h${rnd() * 94}`, "none", base, rnd() * 0.4, 0.9),
      ) +
      many(137, (i) =>
        path(
          `M${x - 8 + (rnd() - 0.5) * (35 + i * 0.61)} ${y + i * 0.62}h${rnd() * 22}`,
          "none",
          light,
          rnd() * 0.82,
          1.25,
        ),
      )
    )
  }
  if (profile === "gaming") {
    s += `<circle cx="831" cy="98" r="69" fill="url(#sun)" mask="url(#disc)"/>`
    s += mountain(131, 28, "#702286", 4, "#ff75e1")
    for (let l = 0; l < 2; l++) {
      for (let x = 270; x < 1100;) {
        let w = 6 + rnd() * (l ? 29 : 15),
          h = (0.22 + rnd() * 0.78) * (16 + Math.min(1, Math.abs(x - 832) / 155) * 86) * (l ? 0.86 : 1)
        let y = 150 - h
        s += path(
          `M${x} 151V${y}h${w}V151`,
          l ? "#191038" : "#49206d",
          l ? "#a34ada" : "#ee7bfd",
          1,
          0.55,
        )
        if (rnd() > 0.75) s += path(`M${x + w / 2} ${y}v-16`, "none", "#ffc2f8", 0.7, 1.2)
        if (rnd() > 0.6)
          s += path(
            `M${x + 2} ${y + 3}v${h * 0.7}`,
            "none",
            rnd() > 0.45 ? "#fe36cf" : "#63cfff",
            0.87,
            1.7,
          )
        for (let j = 0; j < h / 5 - 1; j++)
          if (rnd() > 0.55)
            s += path(
              `M${x + 4} ${y + j * 5 + 3}h${w * 0.43}`,
              "none",
              rnd() > 0.55 ? "#fa72ea" : "#a497ff",
              0.67,
              1,
            )
        x += w
      }
    }
    s += path("M0 149H1100V230H0Z", "url(#ground)", "#ef54fb")
    s += many(50, (i) =>
      path(`M${831 + (i - 25) * 7} 149L${831 + (i - 25) * 96} 217`, "none", "#b153f4", 0.65, 0.9),
    )
    s += many(8, (i) => path(`M0 ${149 + 1.33 ** (i + 1) * 3}H1100`, "none", "#ab4efa", 0.8, 0.9))
    s += path("M816 149L611 213H1040L846 149Z", "#140e32", "#fe46ce", 1, 2)
    s += path("M783 157L568 210 M882 157L1095 210", "none", "#6de6ff", 0.9, 1.8)
  } else if (profile === "balanced") {
    s +=
      `<g filter="url(#soft)">` +
      many(24, (i) =>
        path(
          `M300 ${46 + i} Q570 ${-96 + i * 4} 736 ${66 + i * 0.4} T1130 ${-61 + i * 3}`,
          "none",
          "url(#glitter)",
          0.32,
          3,
        ),
      ) +
      "</g>"
    s += many(38, (i) =>
      path(
        `M270 ${45 + i} Q580 ${-93 + i * 3.2} 737 ${62 + i * 0.54} T1120 ${-65 + i * 3}`,
        "none",
        "url(#glitter)",
        0.05 + i * 0.003,
        1.5,
      ),
    )
    s += dot(875, 64, 19, "#deffff") + dot(875, 64, 65, "url(#halo)", 0.52)
    s += mountain(122, 42, "#1f6578", 1, "#86dfdd") + mountain(131, 38, "#14415c", 2, "#46abbb")
    s += water(875, 142, "#66f4f7", "#9bffed")
    for (const x of [555, 1064])
      s += many(58, () => {
        const a = x + rnd() * 150 - 75,
          y = rnd() * 62 + 16
        return path(
          `M${a} ${173 - y}l6 ${y * 0.4} -3 -2 6 ${y * 0.32} -5 -3 8 ${y * 0.38}h-24l8 -${y * 0.38} -5 3 6 -${y * 0.32} -3 2Z`,
          "#0c2239",
        )
      })
    s += path("M0 167Q520 127 719 177L548 210H0ZM1100 153L964 176 1100 196Z", "#0a2036")
  } else if (profile === "video") {
    s += dot(863, 99, 49, "url(#sun)")
    s += many(24, () =>
      path(
        `M${rnd() * 1100} ${rnd() * 111}l${100 * rnd() + 24} -2 -51 4Z`,
        "#ffb1ac",
        "none",
        rnd() * 0.27,
      ),
    )
    s += mountain(154, 33, "#923552", 4) + water(863, 128, "#ff8761", "#ffcc78")
    s += path(
      "M0 36L499 60 634 102 700 117 768 150 669 163 715 172 784 211H0ZM1100 80L1047 93 998 129 942 153 1062 165 1100 195Z",
      "#2e132f",
    )
    s += many(6, (i) =>
      path(`M${712 + i * 24} ${37 + (i % 3) * 10}q5 -3 8 1q3 -5 9 -5`, "none", "#4e223d", 0.9, 1.5),
    )
  } else {
    s += path("M0 0H1100V210H0Z", "#041338", "none", 0.61)
    s += many(130, (i) =>
      path(
        `M${rnd() * 400 + 490} ${rnd() * 230 - 10} q95 0 149 -42l166 -110`,
        "none",
        i % 3 ? "#308bff" : "#68edff",
        rnd() * 0.51,
        0.4 + rnd() * 1.1,
      ),
    )
    s += many(30, (i) =>
      path(
        `M${460 + i * 21} 233Q${810 + i * 4} 115 ${847 + i * 9} 91L1190 ${-160 + i * 9}`,
        "none",
        i % 5 ? "#3d79ff" : "#78fcff",
        0.55,
        i % 5 ? 1 : 3,
      ),
    )
    for (let i = 3; i >= 0; i--) {
      const y = 50 + i * 30
      s += path(`M868 ${y - 34}l89 37 -89 40 -89 -40Z`, i ? "#11388e" : "#3e92ff", "#b3fbff", 0.94, 1.5)
      s += path(`M779 ${y + 3}l89 40 89 -40v9l-89 42 -89 -42Z`, "#0c4bad", "#50dbff", 1, 1.3)
    }
  }
  return s + "</svg>"
}

export default function render({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector("#lens")
  const $ = (s) => root.querySelector(s),
    all = (s) => [...root.querySelectorAll(s)]
  const themes = {
    gaming: ["Gaming", "#d1a5ff", "#8737f7", "159,83,255", "Low latency"],
    balanced: ["Balanced", "#63efd0", "#008483", "27,194,174", "Everyday use"],
    video: ["Video", "#ffb394", "#e03c61", "255,113,87", "Video streaming"],
    bulk: ["Bulk", "#82d6ff", "#2054e5", "53,145,255", "Maximum throughput"],
  }
  const shapes = {
    logo: "M2 12h4l3-8 4 16 3-11 2 3h4",
    gaming: "M8 6h8q4 0 5 6l1 5q0 4-4 1l-3-3H9l-3 3q-4 3-4-1l1-5q1-6 5-6ZM6 11h4m-2-2v4m7-1h.2m2-2h.2",
    balanced: "M3 8Q6 4 12 8T21 8M3 13Q6 9 12 13T21 13M3 18Q6 14 12 18T21 18",
    bulk: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
    video: "M6 4h12q4 0 4 4v8q0 4-4 4H6q-4 0-4-4V8q0-4 4-4ZM10 9l5 3-5 3Z",
    check: "M5 12l5 5L20 6",
    close: "M5 5l14 14M19 5L5 19",
    download: "M12 3v12m-5-5 5 5 5-5M4 15v4q0 2 2 2h12q2 0 2-2v-4",
    data: "M3 4h18v16H3zM3 9h18M3 14h18M10 9v11",
    limits:
      "M3 7h8m5 0h5M3 17h4m5 0h9M16 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M12 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    rate: "M3 18a10 10 0 1 1 18 0M12 15l5-6M5 18h14",
    wifi: "M2 8q10-9 20 0M5 12q7-6 14 0M8 16q4-4 8 0M12 20h.1",
    pass: "M22 12A10 10 0 1 1 12 2M8 11l4 4 9-11",
  }
  const icon = (id, n = 18) =>
    `<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="${shapes[id]}"/></svg>`
  const names = {
    delta_p95_ms: "P95",
    delta_p99_ms: "P99",
    delta_jitter_ms: "Jitter",
    loaded_missed_pct: "Missed",
  }
  const keys = Object.keys(names).slice(0, 3)
  const escape = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (k) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[k],
    )
  const fmt = (x, n = 2) => (Number.isFinite(x) ? x.toFixed(n) : "—")
  const sign = (x, n = 2) => (x > 0 ? "+" : "") + fmt(x, n)
  const median = (xs) =>
    xs.length === 3 && xs.every(Number.isFinite) ? [...xs].sort((a, b) => a - b)[1] : null
  const label = (l) => (l.load_pct == null ? "Uncapped" : `${l.load_pct}%`)
  const levelText = (l) => (l.load_pct == null ? "Uncapped" : `${l.load_pct}% load`)
  const { reports, rows, profiles } = data
  if (root.lastBatch !== data.batch) delete root.inspectLoad
  root.lastBatch = data.batch
  let profile = data.initial,
    metric = root.lastMetric || keys[0],
    index = 0
  let report, levels, best, limits
  const send = (change) => setTriggerValue("change", { profile, ...change })
  const group = (l) => rows.filter((r) => r.load_pct === l.load_pct).sort((a, b) => a.block - b.block)
  const change = (l, key) => median(group(l).map((r) => r[key]))

  function batch() {
    return `<div class="source"><div class="eyebrow">Recorded batch</div><select aria-label="Recorded batch" id="batch">${data.batches.map((p) => `<option value="${escape(p)}" ${p === data.batch ? "selected" : ""}>${escape(p.replace("batch_plan_capacity_", "").replace(/^(\d{4})(\d\d)(\d\d)T(\d\d)(\d\d)(\d\d)_(\d+)Z_(\d+)$/, "$3/$2/$1 · $4:$5 UTC · $8"))}</option>`).join("")}</select><div class="sub">Android hotspot → Mac</div></div>`
  }
  function settings() {
    return `<div class="spread"><h3 class="line">${icon("limits", 16)}Limits</h3><button class="link" id="reset">Reset</button></div>
        <form>${Object.entries(limits)
          .map(
            ([
              k,
              v,
            ]) => `<label class="field">${names[k]} ${k === "loaded_missed_pct" ? "%" : "Δ ms"}<span class="input">
          <button type="button" aria-label="Decrease ${names[k]}" data-step="-1">−</button>
          <input type="number" name="${k}" aria-label="${names[k]} limit" required min="0" step="any" ${k === "loaded_missed_pct" ? 'max="100"' : ""} value="${v}">
          <button type="button" aria-label="Increase ${names[k]}" data-step="1">+</button></span></label>`,
          )
          .join("")}
          <button type="submit" class="line btn go">Apply limits</button></form>
          <p class="sub">${profile === "bulk" ? "Rank by median throughput. Only missed replies are limited." : "All three trials must meet every limit. Δ measures the change from idle."}</p>`
  }
  function bindSettings() {
    $("#batch").onchange = (e) => send({ batch: e.target.value })
    if (data.error) return
    $("#reset").onclick = () => send({ values: profiles[profile] })
    for (const b of all("[data-step]"))
      b.onclick = () => {
        const input = b.parentNode.querySelector("input")
        const step = input.name === "loaded_missed_pct" ? 0.1 : 0.5
        input.value = +Math.max(
          0,
          Math.min(input.max || Infinity, Number(input.value) + step * b.dataset.step),
        ).toFixed(6)
      }
    $("form").onsubmit = (e) => {
      e.preventDefault()
      const values = Object.fromEntries(all("form input").map((i) => [i.name, Number(i.value)]))
      send({ values })
    }
  }
  function spark(key) {
    const xs = levels.map((l) => (key === "rate" ? l.received_mbps : change(l, keys[0])))
    if (xs.some((x) => !Number.isFinite(x))) return ""
    const chosen = levels.findIndex((l) => l.load_pct === best.load_pct)
    const lo = Math.min(0, ...xs),
      span = Math.max(...xs) - lo || 1
    const pts = xs.map((x, i) => `${3 + i * 16} ${35 - ((x - lo) * 29) / span}`)
    return `<svg class="spark" viewBox="0 0 104 42" aria-hidden="true"><title>All seven loads · dot at the recommended setting</title><defs><linearGradient id="${key}" x2="0" y2="1">
        <stop stop-color="var(--accent)" stop-opacity=".38"/><stop offset="1" stop-color="var(--accent)" stop-opacity="0"/></linearGradient></defs>
        <path d="M${pts.join("L")}V42H3Z" fill="url(#${key})"/><path d="M${pts.join("L")}" fill="none" stroke="var(--accent)" stroke-linejoin="round" stroke-width="2"/>
        <circle cx="${3 + 16 * chosen}" cy="${35 - ((xs[chosen] - lo) * 29) / span}" r="3" stroke="#181828" fill="var(--accent)"/></svg>`
  }
  function banner() {
    const title = best ? (best.target_mbps == null ? "Uncapped" : fmt(best.target_mbps)) : "No match"
    const note = !best
      ? "Adjust the limits to explore other settings."
      : best.load_pct == null
        ? "Highest eligible throughput without a cap."
        : `<b>${best.load_pct}%</b> of calibrated capacity`
    const tile = (
      ico,
      title,
      value,
      unit,
      caption,
      graph,
    ) => `<div class="tile card"><div class="line">${icon(ico, 17)}${title}</div>
          <div class="spread"><div class="val">${value} <span>${unit}</span></div>${graph}</div><div class="sub">${caption}</div></div>`
    return `<section class="hero card"><div class="art">${art(profile)}</div>
            <div class="tag">${icon(profile, 19)}${themes[profile][0]} · Recommended cap</div>
            <div class="big">${title}${best?.target_mbps != null ? " <span>Mbps</span>" : ""}</div>
            <div class="desc">${note}</div><div class="motto">${themes[profile][4]}</div></section>
            ${
              best
                ? `<div class="tiles">
            ${tile("rate", "Median received", fmt(best.received_mbps), "Mbps", "At the recommended setting", spark("rate"))}
            ${tile("logo", "P95 latency change", sign(change(best, keys[0])), "ms", "Median of paired differences", spark("p95"))}
            ${tile(
              "pass",
              "Trials passed",
              best.passed,
              "/ 3",
              "At the recommended setting",
              '<svg class="spark" viewBox="0 0 100 36" aria-hidden="true">' +
                [0, 1, 2]
                  .map(
                    (i) =>
                      `<rect x="${i * 34}" y="16" width="30" height="8" rx="4" fill="var(--accent)"/>`,
                  )
                  .join("") +
                "</svg>",
            )}
            </div>`
                : ""
            }`
  }
  function draw() {
    if (data.error || !reports) return
    const plot = $(".plot")
    const width = plot.getBoundingClientRect().width
    if (!width) return
    const h = 213,
      top = 16,
      base = h - 29,
      left = 34,
      right = 8
    const step = (width - left - right) / levels.length
    const available = rows.map((r) => r[metric]).filter(Number.isFinite)
    const lim = limits[metric],
      show = Number.isFinite(lim)
    const lo = Math.min(0, ...available),
      hi = Math.max(1, ...available, show ? lim : 0)
    const interval = (hi - lo) / 4,
      exp = 10 ** Math.floor(Math.log10(interval))
    const tick = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find((v) => v * exp >= interval) * exp
    const bottom = Math.floor(lo / tick) * tick,
      upper = Math.ceil(hi / tick) * tick
    const y = (v) => base - ((base - top) * (v - bottom)) / (upper - bottom)
    let svg = `<svg viewBox="0 0 ${width} ${h}" aria-hidden="true" font-size="11" fill="#b8bdd4"><defs>
        <linearGradient id="bar" x2="0" y2="1"><stop stop-color="var(--accent)" stop-opacity=".86"/><stop offset="1" stop-color="var(--base)" stop-opacity=".38"/></linearGradient></defs>`
    for (let n = bottom; n <= upper + 0.001; n += tick) {
      svg += `<path d="M${left} ${y(n)}H${width - right}" stroke="#ffffff1b" ${n === 0 ? "" : 'stroke-dasharray="3 4"'}/><text x="${left - 7}" y="${y(n) + 4}" text-anchor="end">${+n.toFixed(2)}</text>`
    }
    let targets = ""
    levels.forEach((l, i) => {
      const x = left + step * (i + 0.5),
        v = change(l, metric),
        w = Math.min(48, step * 0.55),
        selected = index === i
      if (selected)
        svg += `<rect x="${x - step * 0.47}" y="3" width="${step * 0.94}" height="${h - 4}" fill="var(--accent)" opacity=".09" rx="10"/>`
      if (v != null)
        svg += `<rect x="${x - w / 2}" width="${w}" rx="4" y="${Math.min(y(0), y(v))}" height="${Math.max(1, Math.abs(y(0) - y(v)))}" fill="url(#bar)"/>`
      group(l).forEach((r, b) => {
        if (Number.isFinite(r[metric]))
          svg += `<circle cx="${x + (b - 1) * w * 0.27}" cy="${y(r[metric])}" r="3.5" fill="#f0f2ff" stroke="#1f2031" stroke-width="1.15"/>`
      })
      svg += `<text x="${x}" y="${h - 8}" font-weight="${selected ? 700 : 450}" fill="${selected ? "var(--accent)" : "#d3d5e4"}" font-size="${step < 56 ? 10 : 12}" text-anchor="middle">${step < 60 && l.load_pct == null ? "Uncap." : label(l)}</text>`
      targets += `<button class="pick" data-i="${i}" aria-label="Inspect ${levelText(l)}" aria-pressed="${selected}" style="left:${x - step / 2}px;width:${step}px"></button>`
    })
    if (show)
      svg += `<path d="M${left} ${y(lim)}H${width - right}" stroke="#ffa688" stroke-width="1.6" stroke-dasharray="5 4"/>`
    plot.innerHTML = svg + "</svg>" + targets + '<div class="tip" hidden></div>'
    const tip = $(".tip")
    for (const b of all(".pick")) {
      const i = Number(b.dataset.i),
        l = levels[i]
      b.onmouseenter = b.onfocus = () => {
        tip.innerHTML =
          `<b>${levelText(l)} · ${names[metric]}</b>` +
          group(l)
            .map((r) => `<div class="line">Trial ${r.trial}<span>${sign(r[metric], 3)} ms</span></div>`)
            .join("") +
          `<div class="line">Median<b>${sign(change(l, metric), 3)}</b></div>`
        tip.hidden = false
        tip.style.left =
          Math.max(
            0,
            Math.min(
              width - tip.offsetWidth,
              left + step * (i + 0.5) + (i > 3 ? -tip.offsetWidth - 15 : 15),
            ),
          ) + "px"
      }
      b.onmouseleave = b.onblur = () => (tip.hidden = true)
      b.onclick = () => selectLevel(i, b.matches(":focus-visible"))
    }
  }
  function details() {
    const l = levels[index]
    const reasons = (r) =>
      (l.failures[r.block] || [])
        .map((v) =>
          escape(v).replace(
            /delta_p95_ms|delta_p99_ms|delta_jitter_ms|loaded_missed_pct/g,
            (k) => names[k] + (k === "loaded_missed_pct" ? " %" : " Δ ms"),
          ),
        )
        .join("<br>")
    $(".detail").innerHTML =
      `<div class="section"><h2>Load inspector</h2><span class="chip">${levelText(l)}</span></div>
          <p class="lead">${fmt(l.received_mbps)} <span>Mbps received</span></p>
          <p class="sub">${l.passed} of 3 trials passed · ${names[metric]} change</p>
          <div class="blocks">${group(l)
            .map((r) => {
              const why = reasons(r)
              return `<div class="blockline"><div class="spread"><span>Trial ${r.trial}</span><b>${sign(r[metric])} ms</b><span class="${why ? "fail" : "pass"}">${why ? "Failed" : "Passed"}</span></div>${why ? `<div class="reason">${why}</div>` : ""}</div>`
            })
            .join("")}</div><button id="inspect" class="link">View these three trials →</button>`
    $(".compare").innerHTML =
      `<div class="heading"><h3>Compare profiles</h3><span class="sub">${levelText(l)} · trials passed</span></div>
        <div class="comparer">${Object.keys(themes)
          .map((id) => {
            const result = reports[id].levels.find((x) => x.load_pct === l.load_pct)
            return `<button class="spread" style="--light:${themes[id][1]}" aria-pressed="${profile === id}" data-compare="${id}">
            <span class="line">${icon(id, 16)}${themes[id][0]}</span><b>${result.passed}/3</b></button>`
          })
          .join("")}</div>`
    all("[data-compare]").forEach(
      (b) => (b.onclick = () => $('[data-profile="' + b.dataset.compare + '"]').click()),
    )
    $("#inspect").onclick = () => openData(group(l), levelText(l))
    all(".row").forEach((el, i) => el.classList.toggle("selected", index === i))
  }
  function selectLevel(i, key) {
    index = i
    root.inspectLoad = label(levels[i])
    details()
    draw()
    if (key) all(".pick")[i].focus({ preventScroll: true })
  }
  function graph() {
    const lim = limits[metric]
    $(".chart").innerHTML =
      `<div class="section"><h2>Latency under load</h2><div class="seg">${keys.map((k) => `<button data-key="${k}" aria-pressed="${metric === k}">${names[k]}</button>`).join("")}</div></div>
          <div class="legend"><span class="line"><i></i>Median Δ (ms)</span><span class="line"><i class="dot"></i>Trial</span>${Number.isFinite(lim) ? `<span class="line"><i class="dash"></i>${lim} ms limit</span>` : ""}</div>
          <div class="plot"></div><div class="sub">Select a load to inspect all three trials.</div>`
    all("[data-key]").forEach(
      (b) =>
        (b.onclick = () => {
          metric = root.lastMetric = b.dataset.key
          graph()
          details()
          $('[data-key="' + metric + '"]').focus({ preventScroll: true })
        }),
    )
    draw()
  }
  function matrix() {
    return `<section class="matrix card"><div class="section"><h2>Trial consistency</h2><span class="sub">Median changes from idle</span></div>
            <div class="scroll"><table><thead><tr>${["Target", "Received Mbps", "Δ P95 ms", "Δ P99 ms", "Δ jitter ms", "Passed"].map((t) => `<th>${t}</th>`).join("")}</tr></thead>
            <tbody>${levels
              .map(
                (
                  l,
                  i,
                ) => `<tr class="row" data-row="${i}"><td><button>${label(l)}</button>${best?.load_pct === l.load_pct && best ? '<span class="medal">Recommended</span>' : ""}</td>
            <td>${fmt(l.received_mbps)}</td>${keys.map((k) => `<td>${sign(change(l, k), 3)}</td>`).join("")}
            <td class="${l.passed === 3 ? "pass" : "fail"}">${l.passed} / 3</td></tr>`,
              )
              .join("")}</tbody></table></div></section>`
  }
  function download(list) {
    const columns = Object.keys(list[0])
    const cell = (v) => {
      let value = String(v ?? "")
      if (typeof v === "string" && /^\s*[=+@-]/.test(v)) value = "'" + value
      return '"' + value.replaceAll('"', '""') + '"'
    }
    const csv = [columns, ...list.map((r) => columns.map((k) => r[k]))]
      .map((r) => r.map(cell).join(","))
      .join("\r\n")
    const a = document.createElement("a")
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }))
    a.download = "laglens-" + list.length + "-trials.csv"
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 5000)
  }
  function openData(list, title) {
    const dlg = $("dialog")
    function show(radio) {
      const cols = Object.keys(list[0]).filter(
        (k) => !radio || k === "trial" || /^(before|after)_/.test(k),
      )
      dlg.innerHTML = `<div class="section"><h2>${title} · ${list.length} trials</h2><div class="actions"><div class="seg"><button id="full" aria-pressed="${!radio}">All fields</button>
             <button id="wifi" aria-pressed="${radio}">Wi-Fi</button></div><button class="btn" id="save">Export rows</button><button class="btn" id="close" aria-label="Close">${icon("close")}</button></div></div>
             <div class="scroll"><table><thead><tr>${cols.map((k) => `<th>${escape(k)}</th>`).join("")}</tr></thead><tbody>${list.map((r) => `<tr>${cols.map((k) => `<td>${escape(r[k] ?? "—")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
      $("#close").onclick = () => dlg.close()
      $("#save").onclick = () => download(list)
      $("#wifi").onclick = () => show(true)
      $("#full").onclick = () => show(false)
    }
    show(false)
    dlg.showModal()
  }
  function screen() {
    const [title, accent, base, tone] = themes[profile]
    root.style.cssText = `--accent:${accent};--base:${base};--tone:${tone}`
    if (!data.error) {
      report = reports[profile]
      levels = report.levels
      best = report.recommendation
      limits = report.limits
      const previous = levels.findIndex((l) => label(l) === root.inspectLoad)
      index = previous >= 0 ? previous : best ? levels.findIndex((l) => l.load_pct === best.load_pct) : 0
    }
    const nav = Object.entries(themes)
      .map(
        ([
          id,
          [name, light, deep],
        ]) => `<button class="nav" data-profile="${id}" aria-pressed="${id === profile}">
            <span class="icon" style="--light:${light};--deep:${deep}">${icon(id, 21)}</span>${name}${id === profile ? `<span class="chosen">${icon("check", 17)}</span>` : ""}</button>`,
      )
      .join("")
    const count = rows?.reduce((n, r) => n + r.idle_sent + r.loaded_sent, 0)
    root.innerHTML = `<div class="shell"><aside><div class="brand"><span class="logo">${icon("logo", 27)}</span>LagLens</div>
          <div class="navbox"><div class="eyebrow">Application profile</div>${nav}</div>
          ${data.error ? "" : `<div class="prefs">${settings()}</div>`}${batch()}</aside>
          <main>${data.notice ? `<p role="alert">${escape(data.notice)}</p>` : ""}
          ${
            data.error
              ? `<section class="card matrix" role="alert">${escape(data.error)}</section>`
              : `
          <header class="spread"><div><h1>Wi-Fi performance</h1>
          <p class="sub">${icon("wifi", 15)}${data.demo ? "Simulated demo" : "Recorded"} · ${rows.length} paired trials · ${count.toLocaleString("en-US")} UDP probes</p></div>
          <div class="actions"><button id="data" class="btn line">${icon("data", 16)}View data</button><button id="csv" class="btn line go">${icon("download", 16)}Export CSV</button></div></header>
          ${banner()}<div class="graphrow"><section class="card chart"></section><section class="card detail" aria-live="polite"></section></div>
          <section class="card compare"></section>${matrix()}<footer>${data.demo ? "Simulated measurements for preview. " : ""}Recommendations apply to this recorded batch. No network settings are changed.</footer>
          <dialog aria-label="Trial measurements"></dialog>`
          }</main></div>`
    all(".nav").forEach(
      (btn) =>
        (btn.onclick = () => {
          if (btn.dataset.profile === profile) return
          profile = btn.dataset.profile
          screen()
          $('[data-profile="' + profile + '"]').focus({ preventScroll: true })
        }),
    )
    bindSettings()
    if (data.error) return
    $("#csv").onclick = () => download(rows)
    $("#data").onclick = () => openData(rows, "Measurements")
    graph()
    details()
    all(".row").forEach(
      (r, i) =>
        (r.onclick = () => {
          selectLevel(i)
          $(".detail").scrollIntoView({ block: "nearest" })
        }),
    )
  }
  screen()
  let width = 0
  const resize = new ResizeObserver(() => {
    if (width !== root.clientWidth) {
      width = root.clientWidth
      draw()
    }
  })
  resize.observe(root)
  return () => resize.disconnect()
}
'''


def _handle_event():
    event = st.session_state["glass_view"].get("change")
    update(st.session_state["glass_settings"], event)


def main():
    st.set_page_config(page_title="LagLens", layout="wide", initial_sidebar_state="collapsed")
    st.html("""<style>
        [data-testid="stHeader"],[data-testid="stToolbar"],#MainMenu,footer{display:none!important}
        .stApp {background:#090a11}
        .stMainBlockContainer{padding:0!important;max-width:none!important}
        .stMainBlockContainer .stVerticalBlock{gap:0!important}
    </style>""")
    state = st.session_state.setdefault("glass_settings", {})
    data = model(Path(__file__).resolve().parents[1] / "data" / "raw", state)
    glass = st.components.v2.component("laglens_glass", html='<div id="lens"></div>', css=CSS, js=JS)
    glass(key="glass_view", data=data, on_change_change=_handle_event)


if __name__ == "__main__":
    main()
