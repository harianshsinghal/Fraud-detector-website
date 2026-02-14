function debounce(func, wait) {
  let timeout;
  return function (...args) {
    clearTimeout(timeout);
    timeout = setTimeout(() => func.apply(this, args), wait);
  };
}

function submitForm(e) {
  const form = document.getElementById('loanForm');
  const btn = form.querySelector('button');
  if (btn) {
    btn.innerText = 'Analyzing...';
    btn.style.opacity = '0.7';
  }
}

const fetchRisk = debounce(async () => {
  const incomeEl = document.getElementById('income');
  const loanEl = document.getElementById('loan');
  const meter = document.getElementById('riskMeter');
  const factorsList = document.getElementById('riskFactors');

  if (!incomeEl || !loanEl) return;

  const income = incomeEl.value;
  const loan = loanEl.value;
  const docSim = 0.9; // Default safe value since slider is removed

  if (!income || !loan) return;

  try {
    const res = await fetch('/api/predict_risk', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ income, loan_amount: loan, doc_sim: docSim })
    });
    const data = await res.json();

    if (data.risk_percent !== undefined) {
      // Update Meter
      const width = Math.min(100, Math.max(0, data.risk_percent));
      if (meter) {
        meter.style.width = width + '%';

        let color = '#198754';
        if (data.risk_score > 0.8) color = '#dc3545';
        else if (data.risk_score > 0.5) color = '#dc3545';
        else if (data.risk_score > 0.2) color = '#ffc107';

        meter.style.background = color;
      }

      // Update Factors
      if (factorsList) {
        factorsList.innerHTML = '';
        if (data.factors.length > 0) {
          data.factors.forEach(f => {
            const li = document.createElement('li');
            li.textContent = f;
            if (f.includes("safe") || f.includes("Safe")) li.className = "safe";
            else if (f.includes("High") || f.includes("exceeds") || f.includes("failed")) li.className = "danger";
            else li.className = "warning";
            factorsList.appendChild(li);
          });
        } else {
          factorsList.innerHTML = '<li>No significant risk factors detected.</li>';
        }
      }

      // Update Result Preview (if visible on page)
      const resultBox = document.getElementById('result');
      if (resultBox) {
        resultBox.style.display = 'block';
      }
    }
  } catch (e) {
    console.error('Risk fetch error:', e);
  }
}, 500);

document.addEventListener('DOMContentLoaded', () => {
  const inputs = document.querySelectorAll('#income, #loan');
  inputs.forEach(el => el.addEventListener('input', fetchRisk));
});