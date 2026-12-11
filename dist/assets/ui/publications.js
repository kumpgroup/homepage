/* Render the public publication catalogue in the browser or during a static build. */
(() => {
  'use strict';

  const recommendedOrder = [
    'Quantum materials & thin films', 'Spintronics & magnonics',
    'Photonics & optoelectronics', 'Biomedical sensing & nanomedicine',
    'Computing & engineering', 'Research policy'
  ];
  const piAliases = ['Mehmet Cengiz Onbaşlı', 'M. C. Onbaşlı', 'M. Onbaşlı',
    'M. Cengiz Onbaşlı', 'Mehmet Onbaşlı', 'Mehmet C. Onbaşlı', 'C. Onbaşlı', 'Onbaşlı M. C.', 'Onbaşlı Mehmet Cengiz'];
  const clean = (value) => String(value ?? '').normalize('NFD')
    .replace(/\p{M}/gu, '').toLowerCase().replaceAll('ı', 'i').replaceAll('ß', 'ss');
  const key = (value) => clean(value).replace(/[^\p{L}\p{N}]/gu, '');
  const slug = (value) => clean(value).replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-|-$/g, '');
  const searchText = (value) => clean(value).replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const html = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
  const countLabel = (count, one, many) => count + ' ' + (count === 1 ? one : many);
  const entryCount = (count) => countLabel(count, 'entry', 'entries');
  const workCount = (count) => countLabel(count, 'work', 'works');
  const collectionNames = { all: 'All', journal: 'Scientific publications', conference: 'Conference contributions' };
  const yearsDescending = (a, b) => b - a;

  function safeUrl(value) {
    try {
      const url = new URL(value);
      return ['https:', 'http:'].includes(url.protocol) ? html(url.href) : '';
    } catch { return ''; }
  }

  function sharedWorkSummary(entries) {
    const groups = [
      ['published paper', 'published papers', p => ['Journal article', 'Conference paper', 'Proceedings paper', 'Conference proceedings paper'].includes(p.type)],
      ['preprint', 'preprints', p => p.type === 'Preprint'],
      ['presentation', 'presentations', p => p.type === 'Conference presentation'],
      ['poster', 'posters', p => p.type === 'Conference poster'],
      ['conference abstract', 'conference abstracts', p => p.type === 'Conference abstract'],
      ['other conference contribution', 'other conference contributions', p => p.collection === 'conference'],
      ['other work', 'other works', () => true]
    ];
    const counted = new Set();
    const labels = [];
    for (const [one, many, matches] of groups) {
      const previousCount = counted.size;
      for (const entry of entries) {
        if (matches(entry)) counted.add(entry.workId);
      }
      const count = counted.size - previousCount;
      if (count || !labels.length) labels.push(countLabel(count, one, many));
    }
    return labels.join(' · ');
  }

  function catalogue(papers, profiles) {
    const piKeys = new Set(piAliases.map(key));
    const byId = new Map();
    for (const source of papers) {
      if (source.id == null) continue;
      const id = String(source.id);
      if (byId.has(id)) continue;
      const workId = String(source.workId || id);
      const authors = Array.isArray(source.authors) ? source.authors.filter(Boolean) : [];
      const authorKeys = new Set(authors.map(key));
      const subject = source.subject || 'Other subjects';
      const citationLabel = [collectionNames[source.collection], source.cvNumber].filter(Boolean).join(' ');
      byId.set(id, {
        ...source, id, workId, authors, subject, authorKeys, includesPI: [...authorKeys].some(name => piKeys.has(name)),
        text: searchText([source.title, authors.join(' '), source.venue, source.year, subject, source.type, citationLabel, source.url].join(' '))
      });
    }
    const all = [...byId.values()].sort((a, b) => (Number(b.year) || 0) - (Number(a.year) || 0) || String(a.title || '').localeCompare(String(b.title || ''), 'en') || a.id.localeCompare(b.id));
    const subjects = [...new Set(all.map(p => p.subject))].sort((a, b) => {
      const rank = subject => recommendedOrder.includes(subject) ? recommendedOrder.indexOf(subject) : recommendedOrder.length;
      return rank(a) - rank(b) || a.localeCompare(b, 'en');
    });
    const people = [];
    const profileNames = new Set();
    for (const profile of profiles) {
      const id = slug(profile.name);
      if (!id || !safeUrl(profile.url) || profileNames.has(id)) continue;
      const aliases = [...new Set([profile.name, ...(profile.aliases || [])].map(key))];
      if (aliases.some(alias => piKeys.has(alias))) continue;
      const matching = all.filter(p => p.includesPI && aliases.some(name => p.authorKeys.has(name)));
      if (!matching.length) continue;
      const workIds = new Set(matching.map(p => p.workId));
      const searchableNames = (profile.aliases || []).concat(profile.name).map(searchText).join(' ');
      for (const entry of all) {
        if (workIds.has(entry.workId)) entry.text += ' ' + searchableNames;
      }
      profileNames.add(id);
      people.push({ ...profile, id, workIds, sharedSummary: sharedWorkSummary(matching) });
    }
    people.sort((a,b) => b.workIds.size - a.workIds.size || a.name.localeCompare(b.name, 'en'));
    const years = [...new Set(all.map(p => p.year).filter(y => /^\d{4}$/.test(String(y))).map(Number))].sort(yearsDescending);
    return { all, subjects, people, years };
  }

  function bibtex(paper) {
    const tex = value => String(value ?? '').replace(/[\\{}%&#_$~^]/g, ch => ({
      '\\': '\\textbackslash{}', '{': '\\{', '}': '\\}', '%': '\\%', '&': '\\&', '#': '\\#',
      '_': '\\_', '$': '\\$', '~': '\\textasciitilde{}', '^': '\\textasciicircum{}'
    })[ch]);
    const type = String(paper.type || '').toLowerCase();
    const kind = ['conference paper', 'proceedings paper', 'conference proceedings paper'].includes(type) ? 'inproceedings' :
      /chapter/.test(type) ? 'incollection' : type === 'journal article' ? 'article' : 'misc';
    const fields = [];
    if (paper.title) fields.push(['title', tex(paper.title)]);
    if (Array.isArray(paper.authors) && paper.authors.length) {
      const names = paper.authors.map(tex);
      if (paper.authorsTruncated) names.push('others');
      fields.push(['author', names.join(' and ')]);
    }
    if (paper.year) fields.push(['year', tex(paper.year)]);
    if (paper.venue) fields.push([kind === 'article' ? 'journal' : kind === 'misc' ? 'howpublished' : 'booktitle', tex(paper.venue)]);
    const note = [kind === 'misc' && paper.type, paper.note].filter(Boolean).join('. ');
    if (note) fields.push(['note', tex(note)]);
    for (const name of ['volume', 'issue', 'pages']) {
      if (paper[name]) fields.push([name === 'issue' ? 'number' : name, tex(paper[name]).replace(/–/g, '--')]);
    }
    if (safeUrl(paper.url)) {
      const doi = String(paper.url).match(/^https?:\/\/(?:dx\.)?doi\.org\/(.+)$/i);
      if (doi) fields.push(['doi', doi[1]]);
      fields.push(['url', paper.url]);
    }
    return '@' + kind + '{' + slug(paper.id) + ',\n' +
      fields.map(([field,value]) => '  ' + field + ' = {' + value + '}').join(',\n') + '\n}';
  }

  function paperRow(paper) {
    const url = safeUrl(paper.url);
    const displayTitle = paper.title || 'Title not recorded';
    const title = url ? '<a href="' + url + '">' + html(displayTitle) + '</a>' : html(displayTitle);
    const collection = collectionNames[paper.collection] || '';
    const collectionLabel = collection + (paper.cvNumber != null ? ' #' + paper.cvNumber : '');
    const names = paper.authors.map(html);
    const byline = names.join(', ') + (paper.authorsTruncated && names.length ? ', et al.' : '');
    const authorLine = names.length > 10 ? '<details class="pub-authors pub-byline"><summary>' +
      names.slice(0,3).join(', ') + '… <span>Show ' + names.length + ' listed authors</span></summary><p>' +
      byline + '</p></details>' : names.length ? '<p class="pub-authors">' + byline + '</p>' : '';
    const venue = [paper.venue, paper.type].filter(Boolean).map(html).join('<span aria-hidden="true"> · </span>');
    const related = paper.relatedSource || { url: paper.conferenceUrl, label: 'Related conference paper' };
    const relatedUrl = safeUrl(related.url);
    const relatedLink = relatedUrl && related.label
      ? '<p class="pub-record-note"><a href="' + relatedUrl + '">' + html(related.label) + '</a></p>' : '';
    return '<li class="pub-paper" id="entry-' + html(slug(paper.id)) + '" data-collection="' + html(paper.collection) +
      '"><div class="pub-year">' + html(paper.year) + '</div><div class="pub-citation">' +
      (collection ? '<p class="pub-origin">' + html(collectionLabel) + '</p>' : '') + '<h4>' + title + '</h4>' + authorLine + '<p class="pub-venue">' + venue + '</p>' +
      (paper.note ? '<p class="pub-record-note">' + html(paper.note) + '</p>' : '') + relatedLink + '<button type="button" class="pub-with-js pub-cite" data-cite="' +
      html(paper.id) + '" aria-label="' + html('BibTeX citation for ' + displayTitle) + '">Cite</button></div></li>';
  }

  function cohortSummary(items) {
    return entryCount(items.length) + ' · ' + workCount(new Set(items.map(p => p.workId)).size) + ' · ' +
      countLabel(new Set(items.map(p => p.subject)).size, 'subject', 'subjects');
  }

  function countsByCollection(items, label) {
    return Object.keys(collectionNames).map(collection => {
      const subset = collection === 'all' ? items : items.filter(item => item.collection === collection);
      return '<span class="pub-static-count" data-count-for="' + collection + '">' + label(subset) + '</span>';
    }).join('');
  }

  function groupResults(index, state, initial = false) {
    const person = index.people.find(p => p.id === state.person);
    const terms = searchText(state.q).split(' ').filter(Boolean);
    const matching = index.all.filter(p =>
      (!state.collection || p.collection === state.collection) && (!state.subject || p.subject === state.subject) && (!state.year || String(p.year) === state.year) &&
      (!state.type || p.type === state.type) && (!person || person.workIds.has(p.workId)) && terms.every(term => p.text.includes(term))
    );
    const groups = index.subjects.map(subject => [subject, matching.filter(p => p.subject === subject)])
      .filter(([, items]) => items.length);
    const summary = cohortSummary(matching);
    const list = groups.map(([subject, items]) => {
      const label = 'pub-subject-' + slug(subject);
      const groupCount = initial ? countsByCollection(items, subset => entryCount(subset.length)) : entryCount(items.length);
      const sourceLists = [...new Set(items.map(item => item.collection).filter(Boolean))].join(' ');
      return '<section class="pub-group" data-lists="' + html(sourceLists) + '" aria-labelledby="' + label + '"><header><h3 id="' +
        label + '">' + html(subject) + '</h3><span>' + groupCount + '</span></header><ul>' +
        items.map(paperRow).join('') + '</ul></section>';
    }).join('') || '<div class="pub-empty"><h3>No matching entries</h3><p>Try another title, author, or year, or clear the filters.</p></div>';
    return { summary, list, matching };
  }

  function collaborators(people) {
    if (!people.length) return '';
    const row = (p) => '<li><div><a class="pub-profile" href="' + safeUrl(p.url) + '">' + html(p.name) +
      '</a>' + (p.affiliation ? '<small>' + html(p.affiliation) + '</small>' : '') +
      '<small>' + html(p.sharedSummary) + '</small></div>' +
      '<button type="button" class="pub-with-js pub-person-count" data-person="' + html(p.id) +
      '" aria-pressed="false" aria-label="' + html('Filter to ' + workCount(p.workIds.size) + ' with ' + p.name) + '">' +
      workCount(p.workIds.size) + '</button><span class="pub-without-js pub-person-count">' + workCount(p.workIds.size) + '</span></li>';
    const main = people.slice(0,5).map(row).join('');
    const rest = people.slice(5).map(row).join('');
    return '<aside id="collaborators" class="pub-aside" aria-label="Collaborators"><details class="pub-panel" open><summary>' +
      '<h2>Collaborators</h2><span class="pub-caret" aria-hidden="true"></span></summary>' +
      '<p>Shared works list both the coauthor and Mehmet Cengiz Onbaşlı. Published papers include journal articles and proceedings papers. Each work counts once.</p>' +
      '<p class="pub-with-js pub-side-hint">Open a name for their website. Select a count to see all entries for their shared works.</p>' +
      '<ul class="pub-people">' + main + '</ul>' + (rest ? '<details class="pub-more"><summary>' +
      countLabel(people.length - 5, 'more collaborator', 'more collaborators') +
      '</summary><ul class="pub-people">' + rest + '</ul></details>' : '') + '</details></aside>';
  }

  function filterTools(index) {
    const pills = ['', ...index.subjects].map(value =>
      '<button type="button" class="pub-pill" data-subject="' + html(value) + '" aria-pressed="' +
      (value === '') + '">' + html(value || 'All subjects') + '</button>').join('');
    const years = index.years.map(y => '<option value="' + html(y) + '">' + html(y) + '</option>').join('');
    const types = [...new Set(index.all.map(p => p.type).filter(Boolean))].sort().map(t =>
      '<option value="' + html(t) + '">' + html(t) + '</option>').join('');
    return '<form class="pub-with-js pub-tools" role="search" aria-label="Publication catalogue">' +
      '<div class="pub-search-row"><label class="pub-search"><span>Search entries</span>' +
      '<input type="search" name="q" placeholder="Title, author, venue, DOI or arXiv ID" autocomplete="off"></label>' +
      '<label class="pub-year-filter"><span>Year</span><select name="year"><option value="">All years</option>' +
      years + '</select></label><label class="pub-type-filter"><span>Type</span><select name="type"><option value="">All types</option>' +
      types + '</select></label></div><div class="pub-subjects" role="group" aria-label="Filter by subject">' +
      pills + '</div></form>';
  }

  function collectionFilter(items) {
    const choices = Object.entries(collectionNames).map(([value, label]) => {
      const count = value === 'all' ? items.length : items.filter(entry => entry.collection === value).length;
      return '<label class="pub-collection"><input type="radio" name="pub-collection" value="' + value +
        '"' + (value === 'all' ? ' checked' : '') + '><span>' + label + ' <b>' + count + '</b></span></label>';
    }).join('');
    return '<fieldset class="pub-collections"><legend>Collection</legend><div>' + choices + '</div></fieldset>';
  }

  function output(index) {
    const initial = groupResults(index, { q: '', subject: '', year: '', person: '' }, true);
    return collectionFilter(index.all) + filterTools(index) + '<div class="pub-layout' + (index.people.length ? '' : ' pub-single') + '">' +
      collaborators(index.people) + '<div class="pub-main"><div class="pub-status-row"><span role="status" tabindex="-1" ' +
      'aria-live="polite" aria-atomic="true" data-summary>' + countsByCollection(index.all, cohortSummary) + '</span>' +
      '<div class="pub-actions"><button type="button" data-reset hidden>Clear filters</button>' +
      '<button type="button" class="pub-with-js" data-export title="Download the displayed entries">Download BibTeX</button></div></div><div class="pub-person-filter" data-person-filter hidden></div>' +
      '<div data-results>' + initial.list + '</div></div></div><dialog class="pub-dialog" aria-labelledby="pub-dialog-title">' +
      '<div class="pub-dialog-head"><h2 id="pub-dialog-title">BibTeX citation</h2>' +
      '<form method="dialog"><button type="submit">Close</button></form></div><p data-dialog-paper></p>' +
      '<pre tabindex="0" data-dialog-citation></pre><div class="pub-dialog-actions"><button type="button" data-copy>Copy citation</button>' +
      '<button type="button" data-save>Download .bib</button></div><p role="status" data-copy-status></p></dialog>';
  }

  function stateFromUrl(index) {
    const params = new URLSearchParams(window.location.search);
    const topic = params.get('subject') || '';
    const year = params.get('year') || '';
    const person = params.get('collaborator') || '';
    return {
      q: params.get('q') || '',
      collection: ['journal','conference'].includes(params.get('collection')) ? params.get('collection') : '',
      subject: index.subjects.find(s => slug(s) === slug(topic)) || '',
      type: index.all.some(p => p.type === params.get('type')) ? params.get('type') : '',
      year: index.years.some(y => String(y) === year) ? year : '',
      person: index.people.find(p => p.id === slug(person))?.id || ''
    };
  }

  function enhance(root, index) {
    const form = root.querySelector('form.pub-tools');
    const panel = root.querySelector('.pub-panel');
    const reset = root.querySelector('[data-reset]');
    const activePerson = root.querySelector('[data-person-filter]');
    const dialog = root.querySelector('.pub-dialog');
    const exportButton = root.querySelector('[data-export]');
    let state = stateFromUrl(index), visible = [], cited = null;
    function download(items, filename) {
      const url = URL.createObjectURL(new Blob([items.map(bibtex).join('\n\n') + '\n'], {type: 'application/x-bibtex;charset=utf-8'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
    }
    if (panel && window.matchMedia('(max-width: 58rem)').matches) panel.open = false;

    function refresh(updateUrl = true) {
      const { summary, list, matching } = groupResults(index, state);
      visible = matching;
      exportButton.disabled = visible.length === 0;
      root.querySelector('[data-results]').innerHTML = list;
      root.querySelector('[data-summary]').textContent = summary;
      form.elements.q.value = state.q;
      form.elements.year.value = state.year;
      form.elements.type.value = state.type;
      for (const radio of root.querySelectorAll('.pub-collections input')) radio.checked = (state.collection || 'all') === radio.value;
      reset.hidden = !(state.collection || state.q || state.year || state.type || state.subject || state.person);
      root.querySelectorAll('[data-subject]').forEach(el => el.setAttribute('aria-pressed', String(el.dataset.subject === state.subject)));
      root.querySelectorAll('[data-person]').forEach(el => el.setAttribute('aria-pressed', String(el.dataset.person === state.person)));
      const person = index.people.find(p => p.id === state.person);
      activePerson.hidden = !person;
      activePerson.innerHTML = person ? '<span>Shared with <strong>' + html(person.name) +
        '</strong> · ' + html(person.sharedSummary) + '</span><button type="button" data-clear-person>Remove</button>' : '';

      if (updateUrl && window.location.protocol !== 'file:') {
        const url = new URL(window.location.href);
        for (const [k,v] of Object.entries({ collection: state.collection, q: state.q, year: state.year, type: state.type, subject: slug(state.subject), collaborator: state.person })) {
          if (v) url.searchParams.set(k,v);
          else url.searchParams.delete(k);
        }
        window.history.replaceState(null, '', url);
      }
    }
    root.querySelector('.pub-collections').addEventListener('change', e => {
      state.collection = e.target.value === 'all' ? '' : e.target.value;
      refresh();
    });
    form.addEventListener('submit', e => e.preventDefault());
    form.elements.q.addEventListener('input', () => { state.q = form.elements.q.value; refresh(); });
    form.elements.year.addEventListener('change', () => { state.year = form.elements.year.value; refresh(); });
    form.elements.type.addEventListener('change', () => { state.type = form.elements.type.value; refresh(); });
    root.addEventListener('click', async e => {
      const button = e.target.closest('button');
      if (!button) return;
      if (button.hasAttribute('data-export')) {
        if (visible.length) download(visible, 'kump-publications.bib');
        return;
      }
      if (button.hasAttribute('data-cite')) {
        cited = index.all.find(p => p.id === button.dataset.cite);
        if (!cited) return;
        dialog.querySelector('[data-dialog-paper]').textContent = cited.title || 'Title not recorded';
        dialog.querySelector('[data-dialog-citation]').textContent = bibtex(cited);
        dialog.querySelector('[data-copy-status]').textContent = '';
        dialog.showModal();
        return;
      }
      if (button.hasAttribute('data-save') && cited) { download([cited], slug(cited.id) + '.bib'); return; }
      if (button.hasAttribute('data-copy') && cited) {
        const box = dialog.querySelector('[data-dialog-citation]');
        const feedback = dialog.querySelector('[data-copy-status]');
        try {
          await navigator.clipboard.writeText(box.textContent);
          feedback.textContent = 'Citation copied.';
        } catch {
          const range = document.createRange();
          range.selectNodeContents(box);
          window.getSelection().removeAllRanges();
          window.getSelection().addRange(range);
          box.focus();
          feedback.textContent = 'Citation selected. Use your copy command.';
        }
        return;
      }
      if (button.hasAttribute('data-subject')) state.subject = button.dataset.subject;
      else if (button.hasAttribute('data-person')) {
        const person = state.person === button.dataset.person ? '' : button.dataset.person;
        state = { collection: '', q: '', year: '', type: '', subject: '', person };
      }
      else if (button.hasAttribute('data-clear-person')) {
        state.person = '';
        form.elements.q.focus();
      } else if (button === reset) {
        state = { collection: '', q: '', year: '', type: '', subject: '', person: '' };
        form.elements.q.focus();
      } else return;
      refresh();
      if (button.hasAttribute('data-person')) {
        if (panel && window.matchMedia('(max-width: 58rem)').matches) panel.open = false;
        const summary = root.querySelector('[data-summary]');
        summary.focus({ preventScroll: true });
        summary.scrollIntoView({ block: 'nearest' });
      }
    });
    window.addEventListener('popstate', () => { state = stateFromUrl(index); refresh(false); });
    root.classList.add('pub-ready');
    refresh(false);
  }

  function safeDataJson(value) {
    return JSON.stringify(value).replaceAll('<', '\\u003c').replaceAll('\u2028', '\\u2028').replaceAll('\u2029', '\\u2029');
  }

  // Build-time and browser output use the same public records and counting rules.
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { catalogue, groupResults, output, bibtex };
    if (require.main === module) {
      const fs = require('node:fs');
      const [paperFile, profileFile, ...supplements] = process.argv.slice(2);
      if (!paperFile || !profileFile) throw Error('Usage: node publications.js papers.json profiles.json [supplement.json ...]');
      const papers = [paperFile, ...supplements].flatMap(file => JSON.parse(fs.readFileSync(file, 'utf8')));
      const profiles = JSON.parse(fs.readFileSync(profileFile, 'utf8'));
      process.stdout.write('<div id="publication-explorer">' + output(catalogue(papers, profiles)) +
        '<script type="application/json" id="kump-publication-data">' + safeDataJson({ papers, profiles }) + '</script></div>');
    }
    return;
  }

  async function start() {
    const root = document.getElementById('publication-explorer');
    if (!root) return;
    try {
      const embedded = root.querySelector('#kump-publication-data');
      let papers, profiles;
      if (embedded) {
        ({ papers, profiles } = JSON.parse(embedded.textContent));
      } else {
        const load = async url => {
          const res = await fetch(url);
          if (!res.ok) throw Error('Publication data unavailable');
          return res.json();
        };
        const paperFiles = root.dataset.papers ? [root.dataset.papers] :
          ['../data/papers.json', '../data/additional-papers.json', '../data/scholar-papers.json'];
        const [sources, authors] = await Promise.all([
          Promise.all(paperFiles.map(load)), load(root.dataset.profiles || '../data/profiles.json')
        ]);
        papers = sources.flat();
        profiles = authors;
      }
      const index = catalogue(papers, profiles);
      if (!root.querySelector('[data-results]')) root.innerHTML = output(index);
      enhance(root, index);
    } catch {
      if (!root.querySelector('[data-results]')) root.innerHTML =
        '<p role="alert">The publication catalogue could not load. <button type="button" data-retry>Try again</button></p>';
      root.querySelector('[data-retry]')?.addEventListener('click', start, { once: true });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
