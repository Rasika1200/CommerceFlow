// Observable Framework config: https://observablehq.com/framework/config
export default {
  title: "CommerceFlow",
  pages: [
    {name: "Late deliveries: which orders to save", path: "/decision"},
    {name: "Customers and lifetime value", path: "/customers"},
    {name: "The platform: bring your own data", path: "/platform"}
  ],
  head: '<link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>📦</text></svg>">',
  header: '<span class="hdr">CommerceFlow <span class="muted">· e-commerce analytics and ML on real data</span></span>',
  footer: 'Built with dbt, DuckDB, XGBoost and Observable Framework from the <a href="https://github.com/Rasika1200/CommerceFlow">CommerceFlow repository</a> by Rasika Nilatkar. Data: Olist (CC BY-NC-SA 4.0) and UCI Online Retail II (non-commercial use).',
  style: "style.css", // imports the air (light) and near-midnight (dark) themes
  toc: true,
  pager: true,
  root: "src"
};
