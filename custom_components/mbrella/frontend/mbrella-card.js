const MB_I18N = {
  nl: {
    title: 'Mbrella overzicht', km: 'km', trips: 'Ritten', amount: 'Vergoeding (€)',
    no_data: 'Geen data beschikbaar.', choose_sensor: 'Kies een trips sensor in de editor.',
    sensor_label: 'Trips sensor', title_label: 'Titel (optioneel)',
    recent_trips: 'Recente vergoedingen', approved: 'Goedgekeurd', pending: 'In behandeling',
    refused: 'Geweigerd', total_year: 'totaal dit jaar', this_month: 'deze maand',
    mode_km: 'km', mode_trips: 'Ritten', mode_eur: '€',
    recent_trips_section: 'Recente ritten', transport_bike: 'Fiets', transport_car: 'Auto', transport_public: 'Openbaar vervoer', round_trip: 'Heen en terug',
    s_trips: 'Ritten sensor', s_allowance: 'Vergoeding sensor', s_km: 'KM sensor',
    s_approved: 'Goedgekeurd sensor', s_pending: 'In behandeling sensor',
    s_refused: 'Geweigerd sensor', s_total: 'Totaal vergoeding sensor',
  },
  en: {
    title: 'Mbrella overview', km: 'km', trips: 'Trips', amount: 'Allowance (€)',
    no_data: 'No data available.', choose_sensor: 'Choose a trips sensor in the editor.',
    sensor_label: 'Trips sensor', title_label: 'Title (optional)',
    recent_trips: 'Recent allowances', approved: 'Approved', pending: 'Pending',
    refused: 'Refused', total_year: 'total this year', this_month: 'this month',
    mode_km: 'km', mode_trips: 'Trips', mode_eur: '€',
    recent_trips_section: 'Recent trips', transport_bike: 'Bike', transport_car: 'Car', transport_public: 'Public transport', round_trip: 'Round trip',
    s_trips: 'Trips sensor', s_allowance: 'Allowance sensor', s_km: 'KM sensor',
    s_approved: 'Approved sensor', s_pending: 'Pending sensor',
    s_refused: 'Refused sensor', s_total: 'Total allowance sensor',
  },
  fr: {
    title: 'Aperçu Mbrella', km: 'km', trips: 'Trajets', amount: 'Indemnité (€)',
    no_data: 'Aucune donnée disponible.', choose_sensor: 'Choisissez un capteur trips dans l\'éditeur.',
    sensor_label: 'Capteur trips', title_label: 'Titre (optionnel)',
    recent_trips: 'Indemnités récentes', approved: 'Approuvé', pending: 'En attente',
    refused: 'Refusé', total_year: 'total cette année', this_month: 'ce mois',
    mode_km: 'km', mode_trips: 'Trajets', mode_eur: '€',
    recent_trips_section: 'Trajets récents', transport_bike: 'Vélo', transport_car: 'Voiture', transport_public: 'Transport public', round_trip: 'Aller-retour',
    s_trips: 'Capteur trajets', s_allowance: 'Capteur indemnité', s_km: 'Capteur km',
    s_approved: 'Capteur approuvé', s_pending: 'Capteur en attente',
    s_refused: 'Capteur refusé', s_total: 'Capteur indemnité totale',
  },
};

function _mb(hass, key) {
  const lang = (hass?.locale?.language || 'en').slice(0, 2).toLowerCase();
  return (MB_I18N[lang] || MB_I18N.en)[key] || MB_I18N.en[key] || key;
}

const MB_STYLES = `
  ha-card { background: var(--card-background-color); color: var(--primary-text-color); border-radius: var(--ha-card-border-radius, 12px); overflow: hidden; }
  .card-header { padding: 14px 16px 0; font-size: 1em; font-weight: 700; display: flex; align-items: center; gap: 8px; }
  .card-header ha-icon { color: var(--primary-color); }
  .section { padding: 12px 16px; }
  .section + .section { border-top: 1px solid var(--divider-color); }
  .stats-row { display: flex; gap: 8px; margin-bottom: 12px; }
  .stat-box { flex: 1; background: var(--secondary-background-color); border-radius: 8px; padding: 8px 10px; text-align: center; }
  .stat-val { font-size: 1.2em; font-weight: 700; color: var(--primary-color); }
  .stat-lbl { font-size: 0.65em; color: var(--secondary-text-color); margin-top: 2px; }
  .nav-row { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .nav-btns { display: flex; align-items: center; gap: 4px; }
  .year-label { font-size: 0.9em; font-weight: 700; }
  .mode-btns { display: flex; gap: 4px; }
  .mode-btn { font-size: 0.7em; padding: 2px 8px; border-radius: 4px; border: 1px solid var(--divider-color); cursor: pointer; background: var(--card-background-color); color: var(--primary-text-color); }
  .mode-btn.active { background: var(--primary-color); color: #fff; border-color: var(--primary-color); }
  .bars { display: flex; gap: 2px; align-items: flex-end; }
  .bar-col { display: flex; flex-direction: column; align-items: center; flex: 1; gap: 1px; }
  .bar-val { font-size: 0.55em; color: var(--secondary-text-color); min-height: 1em; text-align: center; }
  .bar { width: 100%; border-radius: 3px 3px 0 0; transition: height 0.3s; min-height: 2px; }
  .bar-month { font-size: 0.6em; color: var(--secondary-text-color); margin-top: 2px; }
  .nav-btn { background: none; border: none; cursor: pointer; padding: 2px; color: var(--primary-text-color); }
  .nav-btn:disabled { opacity: 0.3; cursor: default; }
  .section-title { font-size: 0.8em; font-weight: 700; color: var(--secondary-text-color); margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.05em; }
  .trip-row { display: flex; align-items: center; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid var(--divider-color); font-size: 0.82em; }
  .trip-row:last-child { border-bottom: none; }
  .trip-left { display: flex; flex-direction: column; gap: 1px; }
  .trip-name { font-weight: 500; }
  .trip-date { font-size: 0.8em; color: var(--secondary-text-color); }
  .trip-right { display: flex; flex-direction: column; align-items: flex-end; gap: 1px; }
  .trip-amount { font-weight: 700; color: var(--primary-color); }
  .trip-km { font-size: 0.8em; color: var(--secondary-text-color); }
  .badge { display: inline-block; font-size: 0.65em; padding: 1px 5px; border-radius: 4px; font-weight: 600; }
  .badge-approved { background: var(--success-color, #4caf50); color: #fff; }
  .badge-pending { background: var(--warning-color, #ff9800); color: #fff; }
  .badge-refused { background: var(--error-color, #e05c6a); color: #fff; }
`;

const MONTHS_SHORT = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];

class MbrellaCard extends HTMLElement {
  constructor() {
    super();
    this._yearIdx = 0;
    this._mode = 'eur';
  }

  set hass(hass) {
    const old = this._hass;
    this._hass = hass;
    if (!old || this._hasChanged(old, hass)) this._render();
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  _hasChanged(old, hass) {
    const sensors = this._allSensors().filter(Boolean);
    if (!sensors.length) return false;
    return sensors.some(s => old.states[s] !== hass.states[s]);
  }

  _sensorsForDevice() {
    const deviceId = this._config?.device_id;
    if (!deviceId) return {};
    const tkeys = {
      trips_sensor: 'trips_count', allowance_sensor: 'allowance_amount',
      km_sensor: 'km_this_month', approved_sensor: 'allowances_approved',
      pending_sensor: 'allowances_pending', refused_sensor: 'allowances_refused',
      total_sensor: 'total_allowance_yearly', trips_recent_sensor: 'trips_recent',
    };
    const result = {};
    if (this._hass?.entities) {
      const deviceEntities = Object.entries(this._hass.entities)
        .filter(([, e]) => e.platform === 'mbrella' && e.device_id === deviceId);
      if (deviceEntities.length) {
        for (const [key, tkey] of Object.entries(tkeys)) {
          const found = deviceEntities.find(([, e]) => e.translation_key === tkey);
          result[key] = found ? found[0] : '';
        }
        return result;
      }
    }
    // Fallback via states
    const suffixes = {
      trips_sensor: '_trips_count', allowance_sensor: '_allowance_amount',
      km_sensor: '_km_this_month', approved_sensor: '_allowances_approved',
      pending_sensor: '_allowances_pending', refused_sensor: '_allowances_refused',
      total_sensor: '_total_allowance', trips_recent_sensor: '_trips_recent',
    };
    const mbStates = Object.keys(this._hass?.states || {}).filter(e => e.startsWith('sensor.'));
    for (const [key, suffix] of Object.entries(suffixes)) {
      result[key] = mbStates.find(e => e.endsWith(suffix)) || '';
    }
    return result;
  }

  _allSensors() {
    return Object.values(this._sensorsForDevice()).filter(Boolean);
  }

  _attr(sensor, key) {
    return this._hass?.states[sensor]?.attributes?.[key];
  }

  _transportIcon(mode) {
    switch ((mode || '').toUpperCase()) {
      case 'BIKE': return 'mdi:bike';
      case 'CAR': return 'mdi:car';
      case 'PUBLIC_TRANSPORT': case 'TRAIN': case 'BUS': return 'mdi:bus';
      case 'WALK': return 'mdi:walk';
      default: return 'mdi:map-marker-path';
    }
  }

  _state(sensor) {
    const s = this._hass?.states[sensor];
    if (!s) return null;
    return parseFloat(s.state) || 0;
  }

  _allYears() {
    const monthly = this._attr(this._sensorsForDevice().trips_sensor, 'monthly') || {};
    return [...new Set(Object.keys(monthly).map(m => m.slice(0, 4)))].sort().reverse();
  }

  _render() {
    if (!this._hass || !this._config) return;
    const t = k => _mb(this._hass, k);
    const c = this._config;
    const s = this._sensorsForDevice();

    if (!s.trips_sensor) {
      this.innerHTML = `<ha-card><style>${MB_STYLES}</style><div class="section" style="color:var(--secondary-text-color);font-size:0.85em;">${t('choose_sensor')}</div></ha-card>`;
      return;
    }

    const tripsMonthly = this._attr(s.trips_sensor, 'monthly') || {};
    const allYears = this._allYears();

    if (!allYears.length) {
      this.innerHTML = `<ha-card><style>${MB_STYLES}</style><div class="section" style="color:var(--secondary-text-color);font-size:0.85em;">${t('no_data')}</div></ha-card>`;
      return;
    }

    const idx = Math.min(Math.max(this._yearIdx, 0), allYears.length - 1);
    const year = allYears[idx];
    const mode = this._mode;
    const title = c.title || t('title');

    // Stats
    const tripsNow = this._state(s.trips_sensor);
    const amountNow = this._state(s.allowance_sensor);
    const kmNow = this._state(s.km_sensor);
    const approved = this._state(s.approved_sensor);
    const pending = this._state(s.pending_sensor);
    const refused = this._state(s.refused_sensor);
    const totalYear = this._state(s.total_sensor);

    // Monthly chart data for selected year
    const monthData = MONTHS_SHORT.map((_, mi) => {
      const key = `${year}-${String(mi + 1).padStart(2, '0')}`;
      const d = tripsMonthly[key] || {};
      return { km: d.km || 0, trips: d.trips || 0, amount: d.amount || 0 };
    });

    const getValue = d => mode === 'km' ? d.km : mode === 'trips' ? d.trips : d.amount;
    const maxVal = Math.max(...monthData.map(getValue), 0.01);
    const totalVal = monthData.reduce((s, d) => s + getValue(d), 0);
    const unit = mode === 'km' ? 'km' : mode === 'trips' ? '' : '€';
    const nowMonth = new Date().getMonth();
    const nowYear = new Date().getFullYear().toString();

    const bars = monthData.map((d, mi) => {
      const val = getValue(d);
      const h = Math.max(Math.round((val / maxVal) * 70), val > 0 ? 2 : 0);
      const isCurrent = year === nowYear && mi === nowMonth;
      const color = isCurrent ? 'var(--primary-color)' : 'var(--primary-color)';
      const opacity = isCurrent ? '1' : '0.45';
      const label = val > 0 ? (mode === 'eur' ? val.toFixed(0) : val.toFixed(0)) : '';
      return `<div class="bar-col">
        <div class="bar-val">${label}</div>
        <div class="bar" style="height:${h}px;background:${color};opacity:${opacity};"></div>
        <div class="bar-month">${MONTHS_SHORT[mi]}</div>
      </div>`;
    }).join('');

    // Recent trips from approved allowances
    const maxItems = c.max_items || 5;
    const recentAllowances = this._attr(s.approved_sensor, 'recent') || [];
    const _badgeClass = s => s === 'approved' ? 'badge-approved' : s === 'refused' ? 'badge-refused' : 'badge-pending';
    const _badgeLabel = s => s === 'approved' ? t('approved') : s === 'refused' ? t('refused') : t('pending');
    const tripRows = recentAllowances.slice(0, maxItems).map(a => {
      const km = a.km ? `${a.km} km` : '';
      const rate = a.rate ? ` · €${a.rate}/km` : '';
      const badge = a.validation_status ? `<span class="badge ${_badgeClass(a.validation_status)}">${_badgeLabel(a.validation_status)}</span>` : '';
      return `<div class="trip-row">
        <div class="trip-left">
          <div class="trip-name">${a.title || a.category || ''}</div>
          <div class="trip-date">${a.date || ''}${badge ? `&nbsp;&nbsp;${badge}` : ''}</div>
        </div>
        <div class="trip-right">
          <div class="trip-amount">€${(a.amount || 0).toFixed(2)}</div>
          <div class="trip-km">${km}${rate}</div>
        </div>
      </div>`;
    }).join('');

    this.innerHTML = `<ha-card>
      <style>${MB_STYLES}</style>
      <div class="card-header"><ha-icon icon="mdi:bike"></ha-icon>${title}</div>

      <div class="section">
        <div class="stats-row">
          <div class="stat-box">
            <div class="stat-val">${kmNow ?? '-'}</div>
            <div class="stat-lbl">km ${t('this_month')}</div>
          </div>
          <div class="stat-box">
            <div class="stat-val">${tripsNow ?? '-'}</div>
            <div class="stat-lbl">${t('trips')} ${t('this_month')}</div>
          </div>
          <div class="stat-box">
            <div class="stat-val">€${amountNow ?? '-'}</div>
            <div class="stat-lbl">${t('amount').replace(' (€)','')} ${t('this_month')}</div>
          </div>
          <div class="stat-box">
            <div class="stat-val">€${totalYear ?? '-'}</div>
            <div class="stat-lbl">${t('total_year')}</div>
          </div>
        </div>
        <div class="stats-row">
          <div class="stat-box">
            <div class="stat-val" style="color:var(--success-color,#4caf50);">${approved ?? '-'}</div>
            <div class="stat-lbl">${t('approved')}</div>
          </div>
          <div class="stat-box">
            <div class="stat-val" style="color:var(--warning-color,#ff9800);">${pending ?? '-'}</div>
            <div class="stat-lbl">${t('pending')}</div>
          </div>
          <div class="stat-box">
            <div class="stat-val" style="color:var(--error-color,#e05c6a);">${refused ?? '-'}</div>
            <div class="stat-lbl">${t('refused')}</div>
          </div>
        </div>
      </div>

      ${c.show_chart !== false ? `<div class="section">
        <div class="nav-row">
          <div class="nav-btns">
            <button id="year-prev" class="nav-btn" ${idx >= allYears.length - 1 ? 'disabled' : ''}><ha-icon icon="mdi:chevron-left" style="--mdc-icon-size:18px;"></ha-icon></button>
            <span class="year-label">${year}</span>
            <button id="year-next" class="nav-btn" ${idx <= 0 ? 'disabled' : ''}><ha-icon icon="mdi:chevron-right" style="--mdc-icon-size:18px;"></ha-icon></button>
          </div>
          <div class="mode-btns">
            <button id="mode-eur" class="mode-btn ${mode === 'eur' ? 'active' : ''}">€</button>
            <button id="mode-km" class="mode-btn ${mode === 'km' ? 'active' : ''}">km</button>
            <button id="mode-trips" class="mode-btn ${mode === 'trips' ? 'active' : ''}">#</button>
            <span style="font-size:0.75em;font-weight:700;margin-left:4px;">${totalVal.toFixed(mode === 'eur' ? 2 : 0)} ${unit}</span>
          </div>
        </div>
        <div class="bars">${bars}</div>
      </div>` : ''}

      ${c.show_trips !== false && tripRows ? `<div class="section">
        <div class="section-title">${t('recent_trips')}</div>
        ${tripRows}
      </div>` : ''}

      ${c.show_recent_trips !== false && s.trips_recent_sensor ? (() => {
        const recentTrips = this._attr(s.trips_recent_sensor, 'trips') || [];
        if (!recentTrips.length) return '';
        const rows = recentTrips.slice(0, maxItems).map(trip => `
          <div class="trip-row">
            <div class="trip-left">
              <div class="trip-name"><ha-icon icon="${this._transportIcon(trip.transport)}" style="--mdc-icon-size:14px;color:var(--primary-color);"></ha-icon> ${trip.name || ''}</div>
              <div class="trip-date">${trip.date || ''}${trip.round_trip ? ' · ↩' : ''}</div>
            </div>
            <div class="trip-right">
              <div class="trip-amount">€${(trip.amount || 0).toFixed(2)}</div>
              <div class="trip-km">${trip.km || 0} km</div>
            </div>
          </div>`).join('');
        return `<div class="section">
          <div class="section-title">${t('recent_trips_section')}</div>
          ${rows}
        </div>`;
      })() : ''}
    </ha-card>`;

    this.querySelector('#year-prev')?.addEventListener('click', e => { e.stopPropagation(); this._yearIdx = Math.min(idx + 1, allYears.length - 1); this._render(); });
    this.querySelector('#year-next')?.addEventListener('click', e => { e.stopPropagation(); this._yearIdx = Math.max(idx - 1, 0); this._render(); });
    this.querySelector('#mode-eur')?.addEventListener('click', e => { e.stopPropagation(); this._mode = 'eur'; this._render(); });
    this.querySelector('#mode-km')?.addEventListener('click', e => { e.stopPropagation(); this._mode = 'km'; this._render(); });
    this.querySelector('#mode-trips')?.addEventListener('click', e => { e.stopPropagation(); this._mode = 'trips'; this._render(); });
  }

  getCardSize() { return 6; }

  static getConfigElement() { return document.createElement('mbrella-card-editor'); }

  static getStubConfig(hass) {
    // Find first mbrella device
    const deviceId = Object.entries(hass.entities || {})
      .find(([, e]) => e.platform === 'mbrella')?.[1]?.device_id || '';
    return { device_id: deviceId };
  }
}

customElements.define('mbrella-card', MbrellaCard);

class MbrellaCardEditor extends HTMLElement {
  set hass(hass) { this._hass = hass; this._tryRender(); }
  setConfig(config) { this._config = { ...config }; this._tryRender(); }
  _tryRender() { if (!this._hass || !this._config) return; this._render(); }
  _fire() { this.dispatchEvent(new CustomEvent('config-changed', { detail: { config: this._config }, bubbles: true, composed: true })); }

  _mbrellaDevices() {
    // Try via hass.entities first, fallback to states
    if (this._hass?.entities && this._hass?.devices) {
      const deviceIds = new Set();
      for (const entity of Object.values(this._hass.entities)) {
        if (entity.platform === 'mbrella' && entity.device_id) {
          deviceIds.add(entity.device_id);
        }
      }
      if (deviceIds.size) {
        return [...deviceIds].map(id => ({
          id,
          name: this._hass.devices[id]?.name_by_user || this._hass.devices[id]?.name || id,
        })).sort((a, b) => a.name.localeCompare(b.name));
      }
    }
    // Fallback: derive device from states
    const mbStates = Object.keys(this._hass?.states || {}).filter(e => e.startsWith('sensor.') && e.includes('mbrella') || this._findMbrellaStates().includes(e));
    if (mbStates.length) return [{ id: 'mbrella_default', name: 'Mbrella' }];
    return [];
  }

  _findMbrellaStates() {
    const tkeys = ['trips_count','allowance_amount','km_this_month','allowances_approved','allowances_pending','allowances_refused','total_allowance_yearly'];
    return Object.entries(this._hass?.entities || {})
      .filter(([, e]) => e.platform === 'mbrella' && tkeys.includes(e.translation_key))
      .map(([id]) => id);
  }

  _findSensorsForDevice(deviceId) {
    const translationKeys = {
      trips_sensor: 'trips_count',
      allowance_sensor: 'allowance_amount',
      km_sensor: 'km_this_month',
      approved_sensor: 'allowances_approved',
      pending_sensor: 'allowances_pending',
      refused_sensor: 'allowances_refused',
      total_sensor: 'total_allowance_yearly',
      trips_recent_sensor: 'trips_recent',
    };
    const candidates = Object.entries(this._hass?.entities || {})
      .filter(([, e]) => e.platform === 'mbrella' && (deviceId === 'mbrella_default' || e.device_id === deviceId));
    const result = {};
    for (const [key, tkey] of Object.entries(translationKeys)) {
      const found = candidates.find(([, e]) => e.translation_key === tkey);
      result[key] = found ? found[0] : '';
    }
    return result;
  }

  _render() {
    const t = k => _mb(this._hass, k);
    const devices = this._mbrellaDevices();
    const currentDevice = this._config.device_id || devices[0]?.id || '';



    const deviceOptions = devices.map(d =>
      `<option value="${d.id}" ${d.id === currentDevice ? 'selected' : ''}>${d.name}</option>`
    ).join('');

    this.innerHTML = `<style>
      .editor { padding: 16px; display: flex; flex-direction: column; gap: 10px; }
      label { font-size: 0.85em; color: var(--secondary-text-color); display: block; margin-bottom: 2px; }
      select, input[type=text] { width: 100%; padding: 8px; border-radius: 6px; border: 1px solid var(--divider-color); background: var(--card-background-color); color: var(--primary-text-color); font-size: 0.9em; box-sizing: border-box; }
      input[type=checkbox] { width: auto; padding: 0; border: none; }
    </style>
    <div class="editor">
      <div><label>${t('title_label')}</label><input id="title" type="text" value="${this._config.title || ''}" /></div>
      <div><label>Device</label><select id="device">${deviceOptions}</select></div>
      <div><label>Max items</label><input type="number" id="max_items" value="${this._config.max_items || 5}" min="1" max="20" style="width:80px;" /></div>
      <div style="margin-top:8px;display:flex;flex-direction:column;gap:6px;">
        <label style="display:flex;align-items:center;gap:8px;font-size:0.85em;color:var(--primary-text-color);cursor:pointer;"><input type="checkbox" id="show_chart" ${this._config.show_chart !== false ? 'checked' : ''}> Show year chart</label>
        <label style="display:flex;align-items:center;gap:8px;font-size:0.85em;color:var(--primary-text-color);cursor:pointer;"><input type="checkbox" id="show_trips" ${this._config.show_trips !== false ? 'checked' : ''}> Show recent allowances</label>
        <label style="display:flex;align-items:center;gap:8px;font-size:0.85em;color:var(--primary-text-color);cursor:pointer;"><input type="checkbox" id="show_recent_trips" ${this._config.show_recent_trips !== false ? 'checked' : ''}> Show recent trips</label>
      </div>
    </div>`;

    this.querySelector('#title').addEventListener('input', e => { this._config.title = e.target.value; this._fire(); });
    this.querySelector('#device')?.addEventListener('change', e => {
      this._config = { ...this._config, device_id: e.target.value };
      this._fire();
    });
    this.querySelector('#max_items')?.addEventListener('change', e => { this._config.max_items = parseInt(e.target.value) || 5; this._fire(); });
    this.querySelector('#show_chart')?.addEventListener('change', e => { this._config.show_chart = e.target.checked; this._fire(); });
    this.querySelector('#show_trips')?.addEventListener('change', e => { this._config.show_trips = e.target.checked; this._fire(); });
    this.querySelector('#show_recent_trips')?.addEventListener('change', e => { this._config.show_recent_trips = e.target.checked; this._fire(); });
  }
}
customElements.define('mbrella-card-editor', MbrellaCardEditor);

const MBRELLA_CARD_VERSION = 'v2.4.0';
console.info(`%c MBRELLA-CARD %c ${MBRELLA_CARD_VERSION} `, 'color:#fff;background:#00C28E;font-weight:700;', 'color:#00C28E;background:#e8faf5;font-weight:700;');

window.customCards = window.customCards || [];
if (!window.customCards.find(c => c.type === 'mbrella-card')) {
  window.customCards.push({ type: 'mbrella-card', name: 'Mbrella Card', description: 'Monthly mobility overview with chart and recent trips.' });
}
