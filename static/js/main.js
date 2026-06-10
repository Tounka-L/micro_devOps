/* ============================================================
   MICRO-CRÉDIT — JavaScript Léger
   - Toggle sidebar mobile
   - Simulation de prêt en temps réel
   - Confirmation de suppression
   - Auto-dismiss messages
   ============================================================ */

document.addEventListener('DOMContentLoaded', () => {

  /* ── Sidebar Toggle (mobile) ────────────────────────────── */
  const menuToggle = document.getElementById('menu-toggle');
  const sidebar    = document.getElementById('sidebar');
  const overlay    = document.getElementById('sidebar-overlay');

  if (menuToggle && sidebar) {
    menuToggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
      if (overlay) overlay.classList.toggle('active');
    });
    if (overlay) {
      overlay.addEventListener('click', () => {
        sidebar.classList.remove('open');
        overlay.classList.remove('active');
      });
    }
  }

  /* ── Auto-dismiss messages ──────────────────────────────── */
  document.querySelectorAll('.alert[data-auto-dismiss]').forEach(el => {
    setTimeout(() => {
      el.style.transition = 'opacity 0.5s ease';
      el.style.opacity = '0';
      setTimeout(() => el.remove(), 500);
    }, 5000);
  });

  /* ── Alert close buttons ────────────────────────────────── */
  document.querySelectorAll('.alert-close').forEach(btn => {
    btn.addEventListener('click', () => {
      const alert = btn.closest('.alert');
      alert.style.opacity = '0';
      setTimeout(() => alert.remove(), 300);
    });
  });

  /* ── Loan Simulation ────────────────────────────────────── */
  const simFields = ['id_montant_demande', 'id_duree_mois', 'id_taux_interet'];
  const simResult = document.getElementById('simulation-result');

  function runSimulation() {
    if (!simResult) return;

    const montantEl = document.getElementById('id_montant_demande') || document.getElementById('montant_demande');
    const dureeEl   = document.getElementById('id_duree_mois')      || document.getElementById('duree_mois');
    const tauxEl    = document.getElementById('id_taux_interet')     || document.getElementById('taux_interet');

    if (!montantEl || !dureeEl || !tauxEl) return;

    const montant = parseFloat(montantEl.value) || 0;
    const duree   = parseInt(dureeEl.value)     || 0;
    const taux    = parseFloat(tauxEl.value)    || 0;

    if (montant > 0 && duree > 0 && taux >= 0) {
      const tauxMensuel  = taux / 100 / 12;
      const totalInteret = montant * tauxMensuel * duree;
      const mensualite   = (montant + totalInteret) / duree;
      const totalRemb    = montant + totalInteret;

      const fmtFCFA = v => new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(v) + ' FCFA';

      const elMens  = document.getElementById('sim-mensualite');
      const elTotal = document.getElementById('sim-total');
      const elInter = document.getElementById('sim-interet');

      if (elMens)  elMens.textContent  = fmtFCFA(mensualite);
      if (elTotal) elTotal.textContent = fmtFCFA(totalRemb);
      if (elInter) elInter.textContent = fmtFCFA(totalInteret);

      simResult.classList.add('visible');
    } else {
      simResult.classList.remove('visible');
    }
  }

  // Attach simulation listeners
  ['montant_demande', 'duree_mois', 'taux_interet',
   'id_montant_demande', 'id_duree_mois', 'id_taux_interet'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener('input', runSimulation);
  });

  runSimulation(); // Run on load if values preset

  /* ── Delete Confirmation ────────────────────────────────── */
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', e => {
      const msg = el.dataset.confirm || 'Êtes-vous sûr de vouloir supprimer cet élément ?';
      if (!confirm(msg)) e.preventDefault();
    });
  });

  /* ── Number formatting inputs ───────────────────────────── */
  // Highlight active nav item
  const currentPath = window.location.pathname;
  document.querySelectorAll('.nav-item').forEach(item => {
    const href = item.getAttribute('href');
    if (href && currentPath.startsWith(href) && href !== '/') {
      item.classList.add('active');
    }
  });

  /* ── Smooth number counters (dashboard) ─────────────────── */
  document.querySelectorAll('[data-count]').forEach(el => {
    const target = parseInt(el.dataset.count);
    if (isNaN(target)) return;
    let start = 0;
    const duration = 1200;
    const step = (timestamp) => {
      if (!start) start = timestamp;
      const progress = Math.min((timestamp - start) / duration, 1);
      el.textContent = Math.floor(progress * target).toLocaleString('fr-FR');
      if (progress < 1) requestAnimationFrame(step);
      else el.textContent = target.toLocaleString('fr-FR');
    };
    requestAnimationFrame(step);
  });

});
