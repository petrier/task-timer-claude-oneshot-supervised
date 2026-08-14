/* Timer screen client.
 *
 * The server owns timer state; this file only renders it. Every mutation returns a
 * fresh snapshot which is applied wholesale, so a tab can never drift into believing
 * something is running when the database says otherwise.
 */
(function () {
  'use strict';

  var POLL_MS = 5000;
  var TICK_MS = 250;
  var NEW_PROJECT = '__new__';

  var rowsEl = document.getElementById('rows');
  var template = document.getElementById('row-template');
  var messageEl = document.getElementById('timer-message');
  var channel = 'BroadcastChannel' in window ? new BroadcastChannel('task-timer') : null;

  var projects = [];
  var rows = [];
  // Rows the user removed from *this view*. Kept in memory only, so a reload restores
  // every open task again — which is what the spec asks for.
  var hiddenTaskIds = new Set();
  // Clocks are drawn from server time, so a skewed browser clock cannot make the
  // displayed elapsed time disagree with what gets persisted.
  var serverOffsetMs = 0;

  function pad(n) { return String(n).padStart(2, '0'); }

  function formatDuration(total) {
    total = Math.max(0, Math.floor(total || 0));
    return pad(Math.floor(total / 3600)) + ':' + pad(Math.floor(total / 60) % 60) + ':' + pad(total % 60);
  }

  function serverNow() { return Date.now() + serverOffsetMs; }

  function api(path, body) {
    var options = body === undefined
      ? {}
      : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) };
    return fetch(path, options).then(function (response) {
      return response.json().catch(function () { return {}; }).then(function (data) {
        if (!response.ok) throw new Error(data.error || 'Something went wrong.');
        return data;
      });
    });
  }

  function showMessage(text) {
    messageEl.textContent = text;
    messageEl.className = 'flash flash-error';
    messageEl.hidden = false;
  }

  function clearMessage() { messageEl.hidden = true; }

  function showRowError(row, text) {
    var el = row.el.querySelector('[data-error]');
    el.textContent = text;
    el.hidden = false;
  }

  function clearRowError(row) { row.el.querySelector('[data-error]').hidden = true; }

  function field(row, selector) { return row.el.querySelector(selector); }

  // --- rows ---------------------------------------------------------------

  function createRow() {
    var el = template.content.cloneNode(true).querySelector('[data-row]');
    var row = { el: el, taskId: null, projectId: null, accumulated: 0, runningSince: null };
    rows.push(row);
    rowsEl.appendChild(el);

    field(row, '[data-action="start"]').addEventListener('click', function () { startRow(row); });
    field(row, '[data-action="stop"]').addEventListener('click', function () { stopRow(row); });
    field(row, '[data-action="end"]').addEventListener('click', function () { endRow(row); });
    field(row, '[data-action="remove"]').addEventListener('click', function () { removeRow(row); });
    field(row, '[data-name]').addEventListener('keydown', function (event) {
      if (event.key === 'Enter') { event.preventDefault(); startRow(row); }
    });
    field(row, '[data-project]').addEventListener('change', function (event) {
      if (event.target.value === NEW_PROJECT) createProjectInline(row);
    });

    populateSelect(row);
    paintRow(row);
    return row;
  }

  /** Reuse a blank row if there is one, so restoring open tasks does not leave gaps. */
  function adoptRow() {
    for (var i = 0; i < rows.length; i++) {
      var row = rows[i];
      if (row.taskId === null && !field(row, '[data-name]').value.trim()) return row;
    }
    return createRow();
  }

  function resetRow(row) {
    row.taskId = null;
    row.projectId = null;
    row.accumulated = 0;
    row.runningSince = null;
    field(row, '[data-name]').value = '';
    field(row, '[data-project]').value = '';
    clearRowError(row);
  }

  function bindTask(row, task) {
    row.taskId = task.id;
    row.projectId = task.project_id;
    row.accumulated = task.accumulated_seconds;
    row.runningSince = task.running_since ? Date.parse(task.running_since) : null;
    var input = field(row, '[data-name]');
    if (document.activeElement !== input) input.value = task.name;
  }

  function populateSelect(row) {
    var select = field(row, '[data-project]');
    var keep = document.activeElement === select || row.projectId === null
      ? select.value
      : String(row.projectId);

    select.innerHTML = '';
    select.appendChild(new Option('Select a project…', ''));
    projects.forEach(function (project) {
      select.appendChild(new Option(project.name, String(project.id)));
    });
    select.appendChild(new Option('+ New project…', NEW_PROJECT));

    var match = Array.prototype.some.call(select.options, function (option) {
      return option.value === keep;
    });
    select.value = match ? keep : '';
  }

  function paintClock(row) {
    var elapsed = row.accumulated;
    if (row.runningSince) elapsed += Math.floor((serverNow() - row.runningSince) / 1000);
    field(row, '[data-clock]').textContent = formatDuration(elapsed);
  }

  function paintRow(row) {
    var running = row.runningSince !== null;
    var bound = row.taskId !== null;

    row.el.classList.toggle('is-running', running);
    // Project and task are locked while running (spec §4.2).
    field(row, '[data-project]').disabled = running;
    field(row, '[data-name]').disabled = running;
    field(row, '[data-action="start"]').disabled = running;
    field(row, '[data-action="stop"]').disabled = !running;
    field(row, '[data-action="end"]').disabled = !bound || running;

    paintClock(row);
  }

  // --- state --------------------------------------------------------------

  function applyState(state, binding) {
    serverOffsetMs = Date.parse(state.server_now) - Date.now();
    projects = state.projects;

    if (binding) {
      if (binding.taskId === null) resetRow(binding.row);
      else binding.row.taskId = binding.taskId;
    }

    var byId = new Map();
    state.tasks.forEach(function (task) { byId.set(task.id, task); });

    // Refresh rows already bound to a task; drop those whose task is gone (ended or
    // deleted, possibly from another tab).
    rows.forEach(function (row) {
      if (row.taskId === null) return;
      var task = byId.get(row.taskId);
      if (task) bindTask(row, task);
      else resetRow(row);
    });

    // Restore open tasks that no row is showing yet.
    var bound = new Set();
    rows.forEach(function (row) { if (row.taskId !== null) bound.add(row.taskId); });
    state.tasks.forEach(function (task) {
      if (bound.has(task.id) || hiddenTaskIds.has(task.id)) return;
      bindTask(adoptRow(), task);
    });

    rows.forEach(function (row) { populateSelect(row); paintRow(row); });
    if (rows.length === 0) createRow();
  }

  function broadcast() { if (channel) channel.postMessage('changed'); }

  function mutate(row, path, body) {
    return api(path, body).then(function (state) {
      clearRowError(row);
      applyState(state, { row: row, taskId: state.task_id === undefined ? null : state.task_id });
      broadcast();
    }).catch(function (error) {
      showRowError(row, error.message);
    });
  }

  // --- actions ------------------------------------------------------------

  function startRow(row) {
    var project = field(row, '[data-project]').value;
    var name = field(row, '[data-name]').value.trim();
    if (!project || project === NEW_PROJECT) return showRowError(row, 'Select a project first.');
    if (!name) return showRowError(row, 'Enter a task name first.');
    mutate(row, '/api/start', { project_id: Number(project), name: name });
  }

  function stopRow(row) {
    if (row.taskId === null) return;
    mutate(row, '/api/stop', { task_id: row.taskId });
  }

  function endRow(row) {
    if (row.taskId === null) return;
    mutate(row, '/api/end', { task_id: row.taskId });
  }

  function removeRow(row) {
    if (row.runningSince) return showRowError(row, 'Stop the timer before removing this row.');
    if (row.taskId !== null) {
      var ok = confirm('Remove this row? The task and its recorded time stay in the Task Log.');
      if (!ok) return;
      hiddenTaskIds.add(row.taskId);
    }
    rows = rows.filter(function (candidate) { return candidate !== row; });
    row.el.remove();
    if (rows.length === 0) createRow();
  }

  function createProjectInline(row) {
    var select = field(row, '[data-project]');
    var fallback = row.projectId === null ? '' : String(row.projectId);
    var name = (prompt('New project name:') || '').trim();
    if (!name) { select.value = fallback; return; }

    api('/api/projects', { name: name }).then(function (state) {
      clearRowError(row);
      applyState(state);
      select.value = String(state.project_id);
      broadcast();
    }).catch(function (error) {
      showRowError(row, error.message);
      select.value = fallback;
    });
  }

  function refresh() {
    return api('/api/state').then(function (state) {
      clearMessage();
      applyState(state);
    }).catch(function () {
      showMessage('Cannot reach the Task Timer server. Retrying…');
    });
  }

  // --- wiring -------------------------------------------------------------

  document.getElementById('add-row').addEventListener('click', function () { createRow(); });

  if (channel) channel.onmessage = function () { refresh(); };
  document.addEventListener('visibilitychange', function () {
    if (!document.hidden) refresh();
  });

  setInterval(function () { rows.forEach(paintClock); }, TICK_MS);
  setInterval(refresh, POLL_MS);
  refresh();
})();
