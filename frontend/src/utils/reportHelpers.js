/**
 * reportHelpers.js
 * Generic utilities for report display — works for any website, any bug data.
 * No hardcoded assumptions about specific bug titles or website content.
 */

// ── FIX 1: Test label mapping ─────────────────────────────────────────────────

/**
 * Converts a raw internal test code (e.g. "f2", "observation", "i1") into a
 * human-readable label. Returns null if the code should be hidden entirely.
 */
export function getTestLabel(rawCode) {
  if (!rawCode) return null

  const code = rawCode.toLowerCase().trim()

  // Known mappings — extend as needed
  const knownLabels = {
    'observation':                           'Visual Analysis',
    'responsiveness finding (tablet & mobile)': 'Mobile/Tablet',
    'responsiveness finding (tablet)':       'Tablet Layout',
    'responsiveness finding (mobile)':       'Mobile Layout',
    'responsiveness finding':                'Responsiveness',
    'image_validator':                       'Image Check',
    'link_checker':                          'Link Check',
    'accessibility':                         'Accessibility',
    'form_validation':                       'Form Validation',
    'console_error':                         'Console Error',
    'network_failure':                       'Network',
    'security':                              'Security',
    'xss':                                   'Security',
    'duplicate_submit':                      'Form Behavior',
    'performance':                           'Performance',
    'seo':                                   'SEO',
    'broken_link':                           'Broken Link',
    'visual_regression':                     'Visual Check',
  }

  // Check known labels first (longer/more-specific keys checked first)
  const sortedKeys = Object.keys(knownLabels).sort((a, b) => b.length - a.length)
  for (const key of sortedKeys) {
    if (code.includes(key)) return knownLabels[key]
  }

  // Hide short internal codes like "f2", "i1", "e3"
  if (/^[a-z]\d+$/i.test(rawCode.trim())) return null

  // Hide multi-code strings like "f2 f4 i1" or "f2 i1"
  if (/^([a-z]\d+\s*)+$/i.test(rawCode.trim())) return null

  // Fallback: clean up whatever code arrives
  const cleaned = rawCode
    .replace(/[_-]/g, ' ')
    .replace(/\b\w/g, c => c.toUpperCase())
    .trim()

  return cleaned || null
}


// ── FIX 2: Category detection & grouping ────────────────────────────────────

/**
 * Derives a display category for a bug from its data fields.
 * Uses keyword matching — never hardcoded to specific bug titles.
 * Order matters: check most specific patterns first.
 */
export function getBugCategory(bug) {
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

  // Fallback for any unknown category
  return { id: catString.toLowerCase().replace(/\s+/g, '_'), label: `📌 ${catString}`, order: 99 };
}

/**
 * Groups an array of bug objects by category.
 * Returns an array of category objects, each with a `bugs` array, sorted by order.
 */
export function groupBugsByCategory(bugs) {
  if (!bugs || bugs.length === 0) return []

  const groups = {}
  bugs.forEach(bug => {
    const cat = getBugCategory(bug)
    if (!groups[cat.id]) {
      groups[cat.id] = { ...cat, bugs: [] }
    }
    groups[cat.id].bugs.push(bug)
  })

  return Object.values(groups).sort((a, b) => a.order - b.order)
}
