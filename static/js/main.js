document.addEventListener("DOMContentLoaded", () => {
  const navToggle = document.querySelector(".nav-toggle");
  const nav = document.querySelector(".nav");

  if (navToggle && nav) {
    navToggle.addEventListener("click", () => {
      nav.classList.toggle("open");
    });
  }

  // Cart "added" popup
  const cartPopup = document.getElementById("cartPopup");
  const cartPopupClose = document.getElementById("cartPopupClose");

  if (cartPopup) {
    cartPopup.classList.add("show");

    const hidePopup = () => {
      cartPopup.classList.remove("show");
    };

    if (cartPopupClose) {
      cartPopupClose.addEventListener("click", hidePopup);
    }

    cartPopup.addEventListener("click", (e) => {
      if (e.target === cartPopup) hidePopup();
    });

    setTimeout(hidePopup, 2800);
  }

  // Product detail interactive price and quantity
  const sizeSelector = document.getElementById("sizeSelector");
  const detailWeight = document.getElementById("detailWeight");
  const detailBasePriceInput = document.getElementById("detailBasePrice");
  const detailTotal = document.getElementById("detailTotal");
  const detailQtyInput = document.getElementById("detailQty");
  const qtyMinus = document.getElementById("qtyMinus");
  const qtyPlus = document.getElementById("qtyPlus");

  function updateDetailTotal() {
    if (!detailBasePriceInput || !detailTotal || !detailQtyInput || !detailWeight) return;
    const base = parseFloat(detailBasePriceInput.value || "0");
    const weight = detailWeight.value;
    const mult = weight === "500g" ? 1.8 : weight === "1kg" ? 3.4 : 1.0;
    const qty = parseInt(detailQtyInput.value || "1", 10);
    const total = Math.round(base * mult * qty);
    detailTotal.textContent = `₹${total}`;
  }

  if (sizeSelector && detailWeight) {
    sizeSelector.querySelectorAll(".pill").forEach((pill) => {
      pill.addEventListener("click", () => {
        sizeSelector.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
        pill.classList.add("active");
        const weight = pill.getAttribute("data-weight");
        detailWeight.value = weight;
        updateDetailTotal();
      });
    });
  }

  if (qtyMinus && qtyPlus && detailQtyInput) {
    qtyMinus.addEventListener("click", () => {
      const current = parseInt(detailQtyInput.value || "1", 10);
      if (current > 1) {
        detailQtyInput.value = String(current - 1);
        updateDetailTotal();
      }
    });
    qtyPlus.addEventListener("click", () => {
      const current = parseInt(detailQtyInput.value || "1", 10);
      detailQtyInput.value = String(current + 1);
      updateDetailTotal();
    });
  }

  updateDetailTotal();

  // List product cards: change visible price when weight is selected
  const productForms = document.querySelectorAll(".product-form");
  productForms.forEach((form) => {
    const select = form.querySelector("select[name='weight']");
    const card = form.closest(".product-card");
    if (!card || !select) return;
    const priceSpan = card.querySelector(".product-price-value");
    if (!priceSpan) return;
    const base = parseFloat(priceSpan.getAttribute("data-base") || "0");

    const updateCardPrice = () => {
      const weight = select.value;
      const mult = weight === "500g" ? 1.8 : weight === "1kg" ? 3.4 : 1.0;
      const price = Math.round(base * mult);
      priceSpan.textContent = `₹${price}`;
    };

    select.addEventListener("change", updateCardPrice);
    updateCardPrice();
  });
});

