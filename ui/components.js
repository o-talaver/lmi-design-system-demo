// Component library: the one place where buttons, cards and badges are defined.
// Both library.html and app.html import this module, so a change here (or in
// tokens.json) shows up in every screen. Colours, sizes and radii come only from
// tokens (var(--...)); check.py fails the build if a raw hex colour appears here.

const base = `
  :host { font-family: var(--font-family); color: var(--color-text); }
`;

class DsButton extends HTMLElement {
  static observedAttributes = ["variant", "disabled"];
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }
  connectedCallback() { this.render(); }
  attributeChangedCallback() { this.render(); }
  render() {
    const variant = this.getAttribute("variant") || "primary";
    const disabled = this.hasAttribute("disabled");
    this.shadowRoot.innerHTML = `
      <style>
        ${base}
        button {
          font: inherit; font-size: var(--font-size-md); cursor: pointer;
          padding: var(--button-padding-y) var(--button-padding-x);
          border-radius: var(--button-radius);
          border: 1px solid var(--color-brand);
        }
        .primary   { background: var(--color-brand); color: var(--color-on-brand); }
        .secondary { background: var(--color-surface); color: var(--color-brand); }
        .danger    { background: var(--color-danger); border-color: var(--color-danger); color: var(--color-on-brand); }
        button:disabled { opacity: .45; cursor: not-allowed; }
        button:focus-visible { outline: 3px solid var(--color-accent); outline-offset: 2px; }
      </style>
      <button class="${variant}" ${disabled ? "disabled" : ""} part="button"><slot></slot></button>`;
  }
}

class DsCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" }).innerHTML = `
      <style>
        ${base}
        article {
          background: var(--color-surface);
          border: 1px solid var(--color-border);
          border-radius: var(--card-radius);
          padding: var(--card-padding);
          display: grid; gap: var(--space-2);
        }
        ::slotted([slot="title"]) { margin: 0; font-size: var(--font-size-lg); }
        ::slotted([slot="meta"]) { color: var(--color-text-muted); font-size: var(--font-size-sm); }
        footer { display: flex; gap: var(--space-2); flex-wrap: wrap; margin-top: var(--space-2); }
      </style>
      <article>
        <slot name="title"></slot>
        <slot name="meta"></slot>
        <slot></slot>
        <footer><slot name="actions"></slot></footer>
      </article>`;
  }
}

class DsBadge extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }
  connectedCallback() {
    const tone = this.getAttribute("tone") || "brand";
    this.shadowRoot.innerHTML = `
      <style>
        ${base}
        span {
          display: inline-block; font-size: var(--font-size-sm);
          padding: 2px var(--space-2); border-radius: 999px;
        }
        .brand  { background: var(--color-brand-soft);  color: var(--color-brand); }
        .accent { background: var(--color-accent-soft); color: var(--color-accent); }
      </style>
      <span class="${tone}"><slot></slot></span>`;
  }
}

customElements.define("ds-button", DsButton);
customElements.define("ds-card", DsCard);
customElements.define("ds-badge", DsBadge);
