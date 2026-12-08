/**
 * Review Lab <-> Google Sheet bridge ("Hotel Review - Agentic Commerce").
 *
 * SETUP (once, about 10 minutes; full steps in STUDIO_GUIDE.md, Part A):
 *  1. Open the Google Sheet  ->  Extensions  ->  Apps Script.
 *  2. Delete everything in Code.gs, paste this whole file, click Save.
 *  3. In the function menu at the top pick  setup  and click Run. Allow the permissions.
 *     setup() creates every tab (README, Settings, Hypotheses, Blocks, Scenarios, Hotels, ReviewBank,
 *     Reviewers, Models, Summary, Verdicts, Results, Runs) and writes a fresh api_token into the Settings tab.
 *     It never deletes data: tabs that already exist keep their rows.
 *  4. Deploy -> New deployment -> type: Web app.
 *       Execute as: Me        Who has access: Anyone
 *     Click Deploy and copy the "Web app URL" (it ends in /exec).
 *  5. In the Review Lab Studio (Data source) paste that URL and the api_token, press "Save and test",
 *     then "Push starter data to Sheet" (fills the empty tabs from the repo), then "Sync from Sheet".
 *
 * Security: the link answers only with the api_token from the Settings tab. Do not share either.
 * If you change this code later: Deploy -> Manage deployments -> Edit (pencil) -> Version: New version -> Deploy.
 * The link stays the same.
 */

var VERSION = 6;   // shown in the Studio's data dialog; bump on every change (sheetdb.EXPECTED_SCRIPT_VERSION)
var PROTECTED_READ = ['Results', 'Verdicts', 'Summary', 'Runs'];              // large tabs, not needed to run experiments
var WRITE_TABS = ['Results', 'Verdicts', 'Summary', 'Runs', 'Models'];   // the website may append/replace these
var SEED_TABS = ['Settings', 'Hypotheses', 'Blocks', 'Scenarios', 'Hotels', 'ReviewBank', 'Reviewers'];
                                                                   // the website may fill these ONCE ("seed")
var TAB_ORDER = ['README', 'Settings', 'Hypotheses', 'Blocks', 'Scenarios', 'Hotels', 'ReviewBank', 'Reviewers',
                 'Models', 'Summary', 'Verdicts', 'Results', 'Runs'];

var HEADERS = {
  'Settings': ['key', 'value', 'meaning'],
  'Hypotheses': ['hypothesis_id', 'enabled', 'family', 'block', 'tests', 'question', 'H0', 'Ha', 'predicted', 'levels',
                 'held_constant', 'human_benchmark', 'new_vs_agent_work', 'headline_if_supported', 'headline_if_not',
                 'sesoi', 'notes'],
  'Blocks': ['block', 'enabled', 'arm', 'cells', 'hypotheses', 'trials_per_cell_per_model', 'what_changes', 'notes'],
  'Scenarios': ['scenario_id', 'enabled', 'kind', 'title', 'city', 'query', 'trip_purpose', 'check_in', 'nights',
                'currency', 'persona_text', 'review_bank', 'placeholder_city', 'placeholder_landmark', 'placeholder_area',
                'room_name', 'location', 'size_sqm', 'bed', 'max_guests', 'view', 'price_per_night', 'taxes_and_fees',
                'amenities', 'policy_cancellation', 'policy_breakfast', 'policy_check_in_out'],
  'Hotels': ['scenario_id', 'position', 'hotel_name'],
  'ReviewBank': ['bank', 'bank_id', 'bank_kind', 'review_id', 'stars', 'title', 'text', 'topics', 'word_count'],
  'Reviewers': ['reviewer_id', 'author', 'home', 'country', 'domestic', 'trip_type'],
  'Models': ['name', 'kind', 'provider', 'model', 'base_url', 'family', 'size_b', 'quantisation', 'serving',
             'temperature', 'max_tokens', 'num_ctx', 'supports_vision', 'api_key_env', 'updated_at'],
  'Summary': ['hypothesis_id', 'family', 'question', 'test_id', 'pooled_over', 'estimate', 'unit', 'ci95', 'q_or_p', 'verdict', 'n_trials', 'conclusion'],   // + one column per model
  'Results': ['experiment', 'hypothesis_ids', 'block', 'cell', 'condition', 'model_name', 'chosen_slot', 'chosen_hotel', 'chosen_was_focal', 'chosen_role', 'chosen_rating', 'chosen_n', 'focal_rating', 'focal_n', 'focal_sd', 'focal_display', 'reason', 'parse_ok', 'scenario_id', 'trial_id', 'timestamp', 'run_id', 'arm', 'cluster_id', 'focal_slots', 'interface', 'reasoning_depth', 'temperature', 'prompt_id', 'attempts', 'error', 'latency_s', 'seed', 'snapshot_sha'],
  'Verdicts': ['timestamp', 'experiment', 'hypothesis_id', 'test_id', 'family', 'arm', 'scale', 'estimate', 'unit', 'ci95_low', 'ci95_high', 'ci90_low', 'ci90_high', 'p', 'q_bh', 'p_tost', 'sesoi', 'significant', 'equivalent', 'verdict', 'decision_H0', 'direction', 'predicted', 'heterogeneity_p', 'n_trials', 'clusters', 'min_cell_n', 'failure_rate', 'gate_passed', 'headline', 'plain_english', 'notes', 'conclusion'],
  'Runs': ['timestamp', 'run_id', 'experiment', 'blocks', 'models', 'mode', 'trials_planned', 'trials_done', 'failures',
           'snapshot_sha', 'git_commit', 'status', 'notes']
};

var README_ROWS = [
  ['How AI Shopping Agents Read Product Reviews: study database', 'How AI shopping agents read review volume, rating and consistency (hotel rooms).'],
  ['What this is', 'The single source of truth for the experiment. The Studio (http://127.0.0.1:8800) reads it, runs the AI agents and writes results back here.'],
  ['You edit', 'Settings, Hypotheses (text only), Blocks (enabled TRUE/FALSE), Scenarios, Hotels, ReviewBank, Reviewers.'],
  ['The Studio writes', 'Summary (START HERE: one row per hypothesis, last column = conclusion), Verdicts (one row per hypothesis x test x model, last column = conclusion), Results (one row per trial, condition in plain words), Runs, Models. Do not edit these.'],
  ['Settings', 'Key/value pairs: experiment name, seed, prompts, interface. api_token is the password of the web-app link: keep it private.'],
  ['Hypotheses', 'AA gate, P1a-P5b (primary), S1-S9 (secondary), robustness arms. The Studio sidebar is built from this tab.'],
  ['Blocks', 'One row per experiment block (contract section 3). Set enabled = FALSE to leave a block out of the plan.'],
  ['Scenarios', '12 hotel scenarios + 1 goods scenario. The room template (price, amenities, ...) is identical for all 4 rooms.'],
  ['Hotels', '4 fictional hotel names per scenario; the planner rotates them over the 4 slots.'],
  ['ReviewBank', 'Review texts written per star level (1-5). stars must agree with the text. word_count is recomputed on Sync.'],
  ['Reviewers', 'Reviewer identities (first name, home city, default trip type).'],
  ['After editing', 'Press "Sync from Sheet" in the Studio. Runs always use a frozen local snapshot, so edits never change a run in progress.'],
  ['Empty Sheet?', 'Run setup() once (Extensions -> Apps Script), deploy, then press "Push starter data to Sheet" in the Studio.']
];

var DEFAULT_SETTINGS = [   // keep in step with sheetdb.DEFAULT_SETTINGS (tested)
  ['experiment_name', 'study_v1', 'Same default as the repo (study_v1). Change it for every new study (e.g. study_v2), so runs never mix. Pilots go to <name>_pilot automatically'],
  ['global_seed', '20261121', 'Seed for all randomisation (positions, names, review draws)'],
  ['prompt_ids', 'main', 'main, or main, para1, para2 for the paraphrase robustness check'],
  ['interface', 'text', 'text (JSON, main) or screenshot (vision models only)'],
  ['reasoning_depth', 'low', 'low (answer + one-line reason) or high'],
  ['parse_retries', '1', 'Re-ask once if the reply is not valid JSON'],
  ['lean_repeats', '2', '2 = the RECOMMENDED lean plan (96 trials per cell, A-A gate kept at 384; 3,360 per model for the primary blocks). Empty = the full design (192 per cell, 6,336 per model). Change only before a study starts'],
  ['pilot_per_cell', '20', 'Trials per cell in a pilot run (not used for confirmation)'],
  ['push_results', 'TRUE', 'Write each trial to the Results tab'],
  ['sesoi_pp', '5 / 10', 'Equivalence margin (pooled / per model) for pp tests, in pp. TO CONFIRM WITH PROF. JHA before pre-registration'],
  ['sesoi_logit', '0.26 / 0.52', 'Same for logit-scale tests (= about 5 / 10 pp at 25%)'],
  ['sesoi_P1a', '2.5 / 5', 'P1a margin, pp per tenfold more reviews (half of Baig\'s ~5 pp/decade). TO CONFIRM WITH PROF. JHA'],
  ['sesoi_P1b', '0.13 / 0.26', 'P1b margin, logit (quadratic term): steps 10->100 and 1,000->10,000 differ by < 0.52 logit (~10 pp). TO CONFIRM'],
  ['sesoi_P3a', '0.06 / 0.12', 'P3a margin, logit per star x decade: the volume effect at 4.5 and 1.5 stars differs by < 0.52 logit (~10 pp). TO CONFIRM'],
  ['api_token', '', 'Password for the web-app link. Leave blank: setup() in Apps Script generates it. Keep private.']
];

/* ------------------------------------------------------------------------------------------- setup */
function setup() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var created = [];
  TAB_ORDER.forEach(function (name, i) {
    var sh = ss.getSheetByName(name);
    if (!sh) { sh = ss.insertSheet(name, i); created.push(name); }
    if (name === 'README') {
      if (sh.getLastRow() === 0) {
        sh.getRange(1, 1, README_ROWS.length, 2).setValues(README_ROWS);
        sh.getRange(1, 1).setFontWeight('bold').setFontSize(14);
        sh.getRange(2, 1, README_ROWS.length - 1, 1).setFontWeight('bold');
        sh.setColumnWidth(1, 170); sh.setColumnWidth(2, 900);
        sh.getRange(1, 2, README_ROWS.length, 1).setWrap(true);
      }
      return;
    }
    if (sh.getLastRow() === 0) {
      var h = HEADERS[name];
      sh.getRange(1, 1, 1, h.length).setValues([h]).setFontWeight('bold').setFontColor('#FFFFFF').setBackground('#2F55D4');
      sh.setFrozenRows(1);
      sh.getRange(2, 1, Math.max(sh.getMaxRows() - 1, 1), h.length).setNumberFormat('@');   // plain text: no date surprises
    }
  });
  // Settings: default rows once, and an api_token if there is none
  var st = ss.getSheetByName('Settings');
  if (st.getLastRow() <= 1) {
    st.getRange(2, 1, DEFAULT_SETTINGS.length, 3).setNumberFormat('@').setValues(DEFAULT_SETTINGS);
    st.setColumnWidth(1, 170); st.setColumnWidth(2, 260); st.setColumnWidth(3, 620);
  }
  var token = getToken_();
  if (!token) {
    token = Utilities.getUuid().replace(/-/g, '');
    setSetting_('api_token', token, 'Password for the web-app link. Filled by setup(). Keep private.');
  }
  // remove the default empty "Sheet1" if it is still there and empty
  var s1 = ss.getSheetByName('Sheet1');
  if (s1 && s1.getLastRow() === 0 && ss.getSheets().length > 1) ss.deleteSheet(s1);
  var msg = 'Review Lab setup done (script version ' + VERSION + '). ' +
            (created.length ? 'Created tabs: ' + created.join(', ') + '. ' : 'All tabs already existed. ') +
            'Your api_token is in the Settings tab. Next: Deploy -> New deployment -> Web app (Execute as: Me, Who has access: Anyone).';
  try { SpreadsheetApp.getUi().alert(msg); } catch (e) { Logger.log(msg); }
  return msg;
}

/* Re-run this if the token leaked: a new token, the old one stops working at once. */
function newToken() {
  var token = Utilities.getUuid().replace(/-/g, '');
  setSetting_('api_token', token, 'Password for the web-app link. Filled by setup(). Keep private.');
  try { SpreadsheetApp.getUi().alert('New api_token written to the Settings tab. Paste it into the Studio again.'); } catch (e) {}
  return token;
}

function setSetting_(key, value, meaning) {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('Settings');
  var values = sh.getDataRange().getDisplayValues();
  for (var i = 1; i < values.length; i++) {
    if (String(values[i][0]).trim() === key) { sh.getRange(i + 1, 2).setNumberFormat('@').setValue(value); return; }
  }
  sh.appendRow([key, value, meaning || '']);
  sh.getRange(sh.getLastRow(), 1, 1, 3).setNumberFormat('@');
}

/* ------------------------------------------------------------------------------------------ helpers */
function getToken_() {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName('Settings');
  if (!sh) return '';
  var values = sh.getDataRange().getDisplayValues();
  for (var i = 1; i < values.length; i++) {
    if (String(values[i][0]).trim() === 'api_token') return String(values[i][1]).trim();
  }
  return '';
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function checkToken_(token) {
  var expected = getToken_();
  return expected !== '' && String(token || '') === expected;
}

function cell_(v) { return v === null || v === undefined ? '' : String(v); }

/* ------------------------------------------------------------------------------------------- read */
function doGet(e) {
  try {
    var p = (e && e.parameter) || {};
    if (!checkToken_(p.token)) return json_({ ok: false, error: 'bad or missing token (see Settings tab: api_token)' });
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var includeAll = p.all === '1';
    var tabs = {};
    ss.getSheets().forEach(function (sh) {
      var name = sh.getName();
      if (!includeAll && PROTECTED_READ.indexOf(name) >= 0) return;
      tabs[name] = sh.getDataRange().getDisplayValues();     // exactly what you see in the cell
    });
    return json_({ ok: true, tabs: tabs, sheet: ss.getName(), version: VERSION, read_at: new Date().toISOString() });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

/* ------------------------------------------------------------------------------------------ write */
function doPost(e) {
  var lock = LockService.getScriptLock();
  try {
    lock.waitLock(30000);
    var body = JSON.parse(e.postData.contents);
    if (!checkToken_(body.token)) return json_({ ok: false, error: 'bad or missing token' });
    var ss = SpreadsheetApp.getActiveSpreadsheet();
    var rows = body.rows || [];

    if (body.action === 'seed') {
      // Fill a user tab from the repo's starter data. Refuses a tab that already has rows unless overwrite is set.
      if (!body.tab || SEED_TABS.indexOf(body.tab) < 0) return json_({ ok: false, error: 'seed is only allowed for ' + SEED_TABS.join(', ') });
      var shs = ss.getSheetByName(body.tab) || ss.insertSheet(body.tab);
      if (shs.getLastRow() > 1 && !body.overwrite) return json_({ ok: true, skipped: true, existing_rows: shs.getLastRow() - 1 });
      var colsS = body.columns || (rows.length ? Object.keys(rows[0]) : HEADERS[body.tab]);
      if (body.tab === 'Settings') {                       // never lose the token
        var tok = getToken_();
        rows = rows.map(function (r) { if (r.key === 'api_token') r.value = tok; return r; });
        if (!rows.some(function (r) { return r.key === 'api_token'; })) rows.push({ key: 'api_token', value: tok, meaning: 'Password for the web-app link.' });
      }
      writeTable_(shs, colsS, rows);
      return json_({ ok: true, written: rows.length, tab: body.tab });
    }

    if (body.action !== 'append' && body.action !== 'replace') return json_({ ok: false, error: 'unknown action ' + body.action });
    if (!body.tab || WRITE_TABS.indexOf(body.tab) < 0) {
      return json_({ ok: false, error: 'the website may only write the Results, Verdicts, Summary, Runs and Models tabs' });
    }
    var sh = ss.getSheetByName(body.tab) || ss.insertSheet(body.tab);

    if (body.action === 'append') {
      if (rows.length === 0) return json_({ ok: true, appended: 0 });
      var header = sh.getLastRow() > 0
        ? sh.getRange(1, 1, 1, Math.max(sh.getLastColumn(), 1)).getDisplayValues()[0].map(String)
        : [];
      while (header.length && header[header.length - 1] === '') header.pop();
      rows.forEach(function (r) { Object.keys(r).forEach(function (k) { if (header.indexOf(k) < 0) header.push(k); }); });
      sh.getRange(1, 1, 1, header.length).setValues([header]).setFontWeight('bold');
      var values = rows.map(function (r) { return header.map(function (k) { return cell_(r[k]); }); });
      var range = sh.getRange(sh.getLastRow() + 1, 1, values.length, header.length);
      range.setNumberFormat('@');
      range.setValues(values);
      return json_({ ok: true, appended: values.length });
    }

    var cols = body.columns || (rows.length ? Object.keys(rows[0]) : []);
    writeTable_(sh, cols, rows);
    return json_({ ok: true, written: rows.length });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}

function writeTable_(sh, cols, rows) {
  sh.clearContents();
  if (!cols || cols.length === 0) return;
  var out = [cols].concat(rows.map(function (r) { return cols.map(function (k) { return cell_(r[k]); }); }));
  var rg = sh.getRange(1, 1, out.length, cols.length);
  rg.setNumberFormat('@');
  rg.setValues(out);
  sh.getRange(1, 1, 1, cols.length).setFontWeight('bold').setFontColor('#FFFFFF').setBackground('#2F55D4');
  sh.setFrozenRows(1);
}
