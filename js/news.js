/**
 * Integrated Cluster News, Regulatory Filings & Live RSS Controller
 */

window.NewsController = {
  currentCluster: 'vizag',
  currentCategory: 'all',
  searchQuery: '',

  async init() {
    this.setupListeners();
    await this.fetchAndRenderNews();
  },

  setupListeners() {
    const catSelect = document.getElementById('news-category-select');
    const searchBox = document.getElementById('news-search-box');

    if (catSelect) {
      catSelect.addEventListener('change', (e) => {
        this.currentCategory = e.target.value;
        this.fetchAndRenderNews();
      });
    }

    if (searchBox) {
      let timer;
      searchBox.addEventListener('input', (e) => {
        clearTimeout(timer);
        timer = setTimeout(() => {
          this.searchQuery = e.target.value.trim();
          this.fetchAndRenderNews();
        }, 250);
      });
    }
  },

  filterByCluster(clusterId) {
    this.currentCluster = clusterId;
    const headingEl = document.getElementById('cluster-news-heading');
    if (headingEl) {
      const cObj = AppState.clusters.find(c => c.id === clusterId);
      headingEl.innerText = cObj
        ? `News, Clearances & Sources: ${cObj.name}`
        : `All-India News, Regulatory Filings & Live RSS Feed`;
    }
    this.fetchAndRenderNews();
  },

  async fetchAndRenderNews() {
    const container = document.getElementById('integrated-news-container');
    if (!container) return;

    container.innerHTML = `
      <div style="padding: 1.5rem; text-align: center; color: var(--ink-muted); font-size: 0.85rem;">
        Fetching verified news reports, government clearances, and live RSS feeds...
      </div>
    `;

    let items = null;
    try {
      const params = new URLSearchParams();
      if (this.currentCluster && this.currentCluster !== 'all') {
        params.append('cluster_id', this.currentCluster);
      }
      if (this.currentCategory && this.currentCategory !== 'all') {
        params.append('category', this.currentCategory);
      }
      if (this.searchQuery) {
        params.append('search', this.searchQuery);
      }
      params.append('live', 'true');

      const res = await fetch(`/api/news?${params.toString()}`);
      if (res.ok) items = await res.json();
    } catch (err) {
      console.log('Using client fallback for news:', err);
    }

    if (!items && window.EMBEDDED_DATA && window.EMBEDDED_DATA.news) {
      items = [...window.EMBEDDED_DATA.news];
      if (this.currentCluster && this.currentCluster !== 'all') {
        items = items.filter(n => n.cluster_id === this.currentCluster || n.cluster_id === 'all');
      }
      if (this.currentCategory && this.currentCategory !== 'all') {
        items = items.filter(n => n.category.toLowerCase().includes(this.currentCategory.toLowerCase()));
      }
      if (this.searchQuery) {
        const q = this.searchQuery.toLowerCase();
        items = items.filter(n => n.title.toLowerCase().includes(q) || n.summary.toLowerCase().includes(q));
      }
    }

    if (!items) {
      container.innerHTML = `<div style="color: var(--accent-crimson); padding: 1rem;">No news articles available.</div>`;
      return;
    }

    AppState.news = items;

      if (items.length === 0) {
        container.innerHTML = `
          <div style="padding: 1.5rem; border: 1px dashed var(--border-medium); text-align: center;">
            <p style="font-size: 0.85rem; color: var(--ink-secondary);">No articles matched this filter.</p>
            <button class="btn-outline" style="margin-top: 0.5rem;" onclick="window.NewsController.resetFilters()">Show All Cluster News</button>
          </div>
        `;
        return;
      }

      container.innerHTML = items.map(item => {
        const isWarn = item.sentiment === 'Warning';
        const isLive = item.is_live === true || item.sentiment === 'Live';
        const rowClass = isLive ? 'news-article-row live' : (isWarn ? 'news-article-row warning' : 'news-article-row');
        const tagClass = isLive ? 'tag-live' : (isWarn ? 'tag-upcoming' : 'tag-operational');

        return `
          <article class="${rowClass}">
            <div class="news-row-top">
              <div>
                <span class="tag ${tagClass}">${item.category}</span>
                <strong style="margin-left: 6px; color: var(--ink-primary);">${item.source}</strong>
              </div>
              <span>${item.date}</span>
            </div>

            <h4 class="news-row-title">${item.title}</h4>
            <p class="news-row-summary">${item.summary}</p>

            <div class="news-row-actions">
              <a href="${item.url}" target="_blank" rel="noopener noreferrer" class="source-link-btn">
                Read News Coverage (${item.source.split('/')[0].trim()}) ↗
              </a>
              ${item.gov_url ? `
                <a href="${item.gov_url}" target="_blank" rel="noopener noreferrer" class="source-link-btn" style="background: var(--bg-page); border-color: var(--border-medium); color: var(--ink-primary);">
                  ${item.gov_label || 'Official Portal'} ↗
                </a>
              ` : ''}
              <span style="font-family: var(--font-mono); font-size: 0.7rem; color: var(--ink-muted); margin-left: auto;">
                Impact: ${item.economic_impact_tag}
              </span>
            </div>
          </article>
        `;
      }).join('');
    } catch (err) {
      container.innerHTML = `<div style="color: var(--accent-crimson); padding: 1rem;">Error loading news feed: ${err.message}</div>`;
    }
  },

  resetFilters() {
    this.currentCategory = 'all';
    this.searchQuery = '';
    const catSelect = document.getElementById('news-category-select');
    const searchBox = document.getElementById('news-search-box');
    if (catSelect) catSelect.value = 'all';
    if (searchBox) searchBox.value = '';
    this.fetchAndRenderNews();
  }
};
