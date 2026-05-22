/**
 * generateReport.js
 * PDF/HTML export for WebSpector QA reports.
 * All rendering is data-driven — no hardcoded bug titles or categories.
 */

// ── Inline versions of reportHelpers (no ES module import in blob HTML) ──────

function _getTestLabel(rawCode) {
  if (!rawCode) return null
  const code = rawCode.toLowerCase().trim()
  const knownLabels = {
    'observation':                              'Visual Analysis',
    'responsiveness finding (tablet & mobile)': 'Mobile/Tablet',
    'responsiveness finding (tablet)':          'Tablet Layout',
    'responsiveness finding (mobile)':          'Mobile Layout',
    'responsiveness finding':                   'Responsiveness',
    'image_validator':                          'Image Check',
    'link_checker':                             'Link Check',
    'accessibility':                            'Accessibility',
    'form_validation':                          'Form Validation',
    'console_error':                            'Console Error',
    'network_failure':                          'Network',
    'security':                                 'Security',
    'xss':                                      'Security',
    'duplicate_submit':                         'Form Behavior',
    'performance':                              'Performance',
    'seo':                                      'SEO',
    'broken_link':                              'Broken Link',
    'visual_regression':                        'Visual Check',
  }
  const sortedKeys = Object.keys(knownLabels).sort((a, b) => b.length - a.length)
  for (const key of sortedKeys) {
    if (code.includes(key)) return knownLabels[key]
  }
  if (/^[a-z]\d+$/i.test(rawCode.trim())) return null
  if (/^([a-z]\d+\s*)+$/i.test(rawCode.trim())) return null
  const cleaned = rawCode.replace(/[_-]/g, ' ').replace(/\b\w/g, c => c.toUpperCase()).trim()
  return cleaned || null
}

function _getBugCategory(bug) {
  const catString = bug.category || 'General';

  const categoryMap = {
    'Security': { id: 'security', label: '🔒 Security', order: 1 },
    'Accessibility': { id: 'accessibility', label: '♿ Accessibility', order: 2 },
    'Forms & Validation': { id: 'forms', label: '📋 Forms & Validation', order: 3 },
    'Navigation & Links': { id: 'navigation', label: '🔗 Navigation & Links', order: 4 },
    'Console & Network': { id: 'network', label: '⚡ Console & Network', order: 5 },
    'Performance': { id: 'performance', label: '🚀 Performance', order: 6 },
    'Responsiveness': { id: 'responsive', label: '📱 Responsiveness', order: 7 },
    'Visual Layout': { id: 'visual', label: '🎨 Visual Layout', order: 8 },
    'HTML Structure': { id: 'html', label: '🏗️ HTML Structure', order: 9 },
    'Content': { id: 'content', label: '📝 Content', order: 10 },
    'JavaScript Errors': { id: 'javascript', label: '🐛 JavaScript Errors', order: 11 },
    'General': { id: 'general', label: '📌 General', order: 12 }
  };

  if (categoryMap[catString]) {
    return categoryMap[catString];
  }

  return { id: catString.toLowerCase().replace(/\s+/g, '_'), label: `📌 ${catString}`, order: 99 };
}

function _groupBugsByCategory(bugs) {
  if (!bugs || bugs.length === 0) return []
  const groups = {}
  bugs.forEach(bug => {
    const cat = _getBugCategory(bug)
    if (!groups[cat.id]) groups[cat.id] = { ...cat, bugs: [] }
    groups[cat.id].bugs.push(bug)
  })
  return Object.values(groups).sort((a, b) => a.order - b.order)
}

// ── Severity colour map ───────────────────────────────────────────────────────
const SEV_COLOR = {
  critical: '#EF4444',
  major:    '#F59E0B',
  minor:    '#6366F1',
}

// ── Individual bug card HTML (used in PDF) ────────────────────────────────────
function _bugCardHTML(bug, index) {
  const sev      = (bug.severity || 'minor').toLowerCase()
  const color    = SEV_COLOR[sev] || '#6366F1'


  const categoryBadge = bug.category
    ? `<span style="font-size:11px;font-weight:600;color:#818CF8;
        background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.2);
        padding:2px 8px;border-radius:4px;">${bug.category}</span>`
    : ''

  const evidenceBlock = bug.evidence
    ? `<div style="margin-bottom:16px;">
        <p style="font-size:10px;font-weight:700;text-transform:uppercase;
          letter-spacing:0.06em;color:#94A3B8;margin:0 0 6px 0;">Evidence</p>
        <div style="background:#1E293B;color:#94A3B8;font-family:monospace;
          font-size:11px;padding:10px 12px;border-radius:6px;line-height:1.5;
          word-break:break-all;">${bug.evidence}</div>
      </div>`
    : ''

  const stepsBlock = (bug.reproduction_steps && bug.reproduction_steps.length)
    ? `<div style="margin-bottom:16px;">
        <p style="font-size:10px;font-weight:700;text-transform:uppercase;
          letter-spacing:0.06em;color:#94A3B8;margin:0 0 8px 0;">Reproduction Steps</p>
        <ol style="margin:0;padding-left:20px;">
          ${bug.reproduction_steps.map(s =>
            `<li style="font-size:12px;color:#475569;margin-bottom:4px;line-height:1.5;">${s}</li>`
          ).join('')}
        </ol>
      </div>`
    : ''

  const fixBlock = bug.suggested_fix
    ? `<div style="background:#F0FDF4;border:1px solid #86EFAC;
        border-radius:6px;padding:12px;">
        <p style="font-size:10px;font-weight:700;text-transform:uppercase;
          letter-spacing:0.06em;color:#16A34A;margin:0 0 6px 0;">✓ Suggested Fix</p>
        <p style="font-size:12px;color:#166534;margin:0;line-height:1.5;">${bug.suggested_fix}</p>
      </div>`
    : ''

  return `
    <div style="border-left:4px solid ${color};background:#F8FAFC;border-radius:8px;
      padding:18px 20px;margin-bottom:14px;page-break-inside:avoid;">
      <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;">
        <span style="font-family:monospace;font-size:11px;background:#E2E8F0;
          padding:2px 7px;border-radius:4px;color:#475569;">
          ${bug.displayNumber !== undefined ? `#b${bug.displayNumber}` : (bug.bug_id || ('B' + String(index + 1).padStart(3, '0')))}
        </span>
        <span style="font-size:10px;font-weight:700;text-transform:uppercase;
          letter-spacing:0.05em;color:${color};background:${color}22;
          padding:3px 9px;border-radius:4px;">
          ${sev}
        </span>
        ${categoryBadge}
        ${typeof bug.confidence === 'number'
          ? `<span style="font-size:11px;color:#94A3B8;">${bug.confidence}% confidence</span>`
          : ''}
      </div>
      <h3 style="font-size:15px;font-weight:600;color:#0F172A;margin:0 0 7px 0;">
        ${bug.title || 'Untitled Bug'}
      </h3>
      <p style="font-size:13px;color:#475569;line-height:1.6;margin:0 0 14px 0;">
        ${bug.description || ''}
      </p>
      ${evidenceBlock}
      ${stepsBlock}
      ${fixBlock}
    </div>`
}

// ── Category bar chart HTML ───────────────────────────────────────────────────
function _categoryBarsHTML(grouped) {
  if (!grouped || grouped.length === 0) return ''

  const colors = ['#6366F1', '#8B5CF6', '#EC4899', '#F43F5E', '#F59E0B', '#10B981', '#3B82F6', '#8B5CF6'];
  const total = grouped.reduce((sum, g) => sum + g.bugs.length, 0);

  return `
    <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;
      padding:20px 24px;margin-bottom:16px;">
      <p style="font-size:10px;font-weight:700;text-transform:uppercase;
        letter-spacing:0.06em;color:#94A3B8;margin:0 0 14px 0;">Issues by Category</p>
      ${grouped.map((g, index) => {
        const count = g.bugs.length;
        const color = colors[index % colors.length];
        const parts = g.label.split(' ');
        const icon = parts[0];
        const labelText = parts.slice(1).join(' ');
        return `
        <div style="margin-bottom:10px;">
          <div style="display:flex;justify-content:space-between;margin-bottom:5px;font-size:12px;">
            <span style="color:${color};font-weight:600;display:flex;gap:8px;"><span>${icon}</span><span>${labelText}</span></span>
            <span style="color:#94A3B8;">${count} (${Math.round(count / total * 100)}%)</span>
          </div>
          <div style="height:7px;background:#E2E8F0;border-radius:4px;overflow:hidden;">
            <div style="height:100%;width:${Math.round(count / total * 100)}%;
              background:${color};border-radius:4px;"></div>
          </div>
        </div>`
      }).join('')}
    </div>`
}


// ── Main HTML generator ───────────────────────────────────────────────────────
export function generateReportHTML(report, url) {
  let rawBugs = report.bugs_found || report.bugs
  if (!rawBugs && report.pages) {
    rawBugs = report.pages.flatMap(p => p.bugs || [])
  }
  rawBugs = rawBugs || []
  
  const allBugs = rawBugs.map(b => ({ ...b }))
  const summary = report.summary || {}
  const now     = new Date().toLocaleDateString('en-US', {
    year: 'numeric', month: 'long', day: 'numeric',
  })

  const criticalCount = summary.critical_bugs ?? allBugs.filter(b => b.severity === 'critical').length
  const majorCount    = summary.major_bugs    ?? allBugs.filter(b => b.severity === 'major').length
  const minorCount    = summary.minor_bugs    ?? allBugs.filter(b => b.severity === 'minor').length
  const totalBugs     = summary.bugs_found    ?? allBugs.length

  // Group bugs by category for PDF
  const grouped = _groupBugsByCategory(allBugs)

  // Assign sequential display numbers starting from 1 in category order
  let currentNum = 1
  grouped.forEach(group => {
    group.bugs.forEach(b => {
      b.displayNumber = currentNum++
    })
  })

  // Build grouped bug HTML
  const groupedBugsHTML = grouped.length > 0
    ? grouped.map(group => `
        <div style="margin-bottom:28px;">
          <div style="display:flex;align-items:center;gap:10px;margin-bottom:12px;
            padding-bottom:10px;border-bottom:2px solid #E2E8F0;">
            <h3 style="font-size:14px;font-weight:700;color:#0F172A;margin:0;">
              ${group.label}
            </h3>
            <span style="font-size:11px;background:#EEF2FF;color:#6366F1;
              border:1px solid #C7D2FE;padding:2px 8px;border-radius:10px;font-weight:600;">
              ${group.bugs.length} issue${group.bugs.length !== 1 ? 's' : ''}
            </span>
          </div>
          ${group.bugs.map((bug, i) => _bugCardHTML(bug, i)).join('')}
        </div>`).join('')
    : '<p style="color:#94A3B8;text-align:center;padding:40px;">No bugs detected.</p>'

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>WebSpector QA Report — ${url}</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', sans-serif;
      color: #0F172A;
      background: #FFFFFF;
    }
    @media print {
      body { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
      .no-print { display: none !important; }
      .page-break { page-break-before: always; }
    }
  </style>
</head>
<body>

<!-- PRINT BUTTON -->
<div class="no-print" style="position:fixed;top:20px;right:20px;z-index:999;display:flex;gap:10px;">
  <button onclick="window.print()" style="background:#6366F1;color:white;border:none;
    padding:12px 24px;border-radius:8px;font-size:14px;font-weight:600;cursor:pointer;">
    ⬇ Download PDF
  </button>
  <button onclick="window.close()" style="background:#E2E8F0;color:#475569;border:none;
    padding:12px 24px;border-radius:8px;font-size:14px;cursor:pointer;">
    ✕ Close
  </button>
</div>

<!-- HEADER -->
<div style="background:linear-gradient(135deg,#0F0F1A 0%,#1A1A2E 100%);color:white;padding:48px 56px;">
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:32px;">
    <div style="width:40px;height:40px;background:#6366F1;border-radius:10px;
      display:flex;align-items:center;justify-content:center;font-size:20px;">⚡</div>
    <div>
      <div style="font-size:18px;font-weight:700;">WebSpector</div>
      <div style="font-size:12px;color:#818CF8;">AI-Powered Website QA</div>
    </div>
    <div style="margin-left:auto;text-align:right;">
      <div style="font-size:12px;color:#94A3B8;">Generated on</div>
      <div style="font-size:14px;color:white;">${now}</div>
    </div>
  </div>
  <h1 style="font-size:28px;font-weight:700;margin-bottom:8px;">QA Report</h1>
  <p style="font-size:14px;color:#94A3B8;margin-bottom:32px;">${url}</p>

  <!-- Summary Cards -->
  <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:16px;">
    <div style="background:rgba(255,255,255,0.08);border-radius:12px;padding:20px;text-align:center;">
      <div style="font-size:36px;font-weight:700;color:#818CF8;">${totalBugs}</div>
      <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em;">Total Bugs</div>
    </div>
    <div style="background:rgba(239,68,68,0.15);border-radius:12px;padding:20px;text-align:center;">
      <div style="font-size:36px;font-weight:700;color:#EF4444;">${criticalCount}</div>
      <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em;">Critical</div>
    </div>
    <div style="background:rgba(245,158,11,0.15);border-radius:12px;padding:20px;text-align:center;">
      <div style="font-size:36px;font-weight:700;color:#F59E0B;">${majorCount}</div>
      <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em;">Major</div>
    </div>
    <div style="background:rgba(99,102,241,0.15);border-radius:12px;padding:20px;text-align:center;">
      <div style="font-size:36px;font-weight:700;color:#818CF8;">${minorCount}</div>
      <div style="font-size:11px;color:#94A3B8;text-transform:uppercase;letter-spacing:0.05em;">Minor</div>
    </div>
  </div>
</div>

<!-- INFO BAR -->
<div style="background:#F1F5F9;padding:16px 56px;display:flex;gap:32px;border-bottom:1px solid #E2E8F0;">
  <div>
    <span style="font-size:11px;color:#94A3B8;">Tests Run: </span>
    <span style="font-size:13px;font-weight:600;color:#0F172A;">${summary.total_tests_run || 'N/A'}</span>
  </div>
  <div>
    <span style="font-size:11px;color:#94A3B8;">Pages Tested: </span>
    <span style="font-size:13px;font-weight:600;color:#0F172A;">${summary.total_pages_tested || summary.pages_tested || 1}</span>
  </div>
  <div>
    <span style="font-size:11px;color:#94A3B8;">Responsiveness: </span>
    <span style="font-size:13px;font-weight:600;color:#0F172A;">${summary.responsiveness_tested ? '✓ Tested' : '—'}</span>
  </div>
  <div>
    <span style="font-size:11px;color:#94A3B8;">Viewports: </span>
    <span style="font-size:13px;font-weight:600;color:#0F172A;">${(summary.viewports_checked || ['desktop']).join(', ')}</span>
  </div>
</div>

<!-- CHARTS -->
<div style="padding:32px 56px 0;">
  <div style="display:grid;grid-template-columns:1fr;gap:16px;">
    ${_categoryBarsHTML(grouped)}
  </div>
</div>

<!-- BUGS LIST -->
<div style="padding:24px 56px 40px;">
  <h2 style="font-size:20px;font-weight:700;color:#0F172A;margin-bottom:24px;">Detected Issues</h2>
  ${groupedBugsHTML}
</div>

<!-- FOOTER -->
<div style="background:#0F172A;color:#94A3B8;padding:24px 56px;
  display:flex;justify-content:space-between;align-items:center;margin-top:40px;">
  <div style="font-size:12px;">Generated by WebSpector — AI-Powered Website QA</div>
  <div style="font-size:12px;">webspector.ai</div>
</div>

</body>
</html>`
}

export function downloadReport(report, url) {
  const html = generateReportHTML(report, url)
  const blob = new Blob([html], { type: 'text/html' })
  const reportUrl = URL.createObjectURL(blob)
  const win = window.open(reportUrl, '_blank')
  if (win) {
    win.focus()
    setTimeout(() => URL.revokeObjectURL(reportUrl), 60000)
  }
}
