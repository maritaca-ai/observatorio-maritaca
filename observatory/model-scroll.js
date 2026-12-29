// The table remains a native scroll container for touch, trackpad and keyboard users.
customElements.define('model-scroll-controls', class extends HTMLElement {
  connectedCallback() {
    const scroller = this.nextElementSibling;
    const table = scroller.querySelector('table');
    const [previous, next] = this.querySelectorAll('button');
    const update = () => {
      const max = scroller.scrollWidth - scroller.clientWidth;
      this.hidden = max <= 1;
      previous.disabled = scroller.scrollLeft <= 1;
      next.disabled = scroller.scrollLeft >= max - 1;
    };
    const move = direction => {
      const width = table.tHead.rows[0].cells[1].getBoundingClientRect().width;
      scroller.scrollBy({
        left: direction * width,
        behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
      });
    };
    this.events = new AbortController();
    const {signal} = this.events;
    previous.addEventListener('click', () => move(-1), {signal});
    next.addEventListener('click', () => move(1), {signal});
    scroller.addEventListener('scroll', update, {signal, passive: true});
    this.resize = new ResizeObserver(update);
    this.resize.observe(scroller);
    this.resize.observe(table);
    update();
  }

  disconnectedCallback() {
    this.events.abort();
    this.resize.disconnect();
  }
});
