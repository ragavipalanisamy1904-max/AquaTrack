/**
 * AquaTrack – Interactive UI Logic
 */
document.addEventListener("DOMContentLoaded", () => {
  initSidebarDrawer();
  initFlashDismiss();
  initQuickPresets();
  initHistoryModals();
  initTipCategoryTabs();
});

function initSidebarDrawer() {
  const sidebar = document.getElementById("sidebar");
  const overlay = document.getElementById("sidebarOverlay");
  const openBtn = document.getElementById("mobileMenuBtn");

  if (!sidebar || !overlay || !openBtn) return;

  const closeSidebar = () => {
    sidebar.classList.remove("open");
    overlay.classList.remove("open");
  };

  openBtn.addEventListener("click", () => {
    sidebar.classList.toggle("open");
    overlay.classList.toggle("open");
  });

  overlay.addEventListener("click", closeSidebar);
}

function initFlashDismiss() {
  document.querySelectorAll(".flash-alert").forEach((alertEl) => {
    const closeBtn = alertEl.querySelector(".flash-close");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => alertEl.remove());
    }
    setTimeout(() => {
      alertEl.style.opacity = "0";
      alertEl.style.transition = "opacity 0.3s ease";
      setTimeout(() => alertEl.remove(), 300);
    }, 6000);
  });
}

function initQuickPresets() {
  const chips = document.querySelectorAll(".preset-chip");
  if (!chips.length) return;

  const amountInput = document.getElementById("id_amount_litres");
  const categorySelect = document.getElementById("id_category");
  const descInput = document.getElementById("id_description");

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      if (amountInput) amountInput.value = chip.dataset.amount || "";
      if (categorySelect) categorySelect.value = chip.dataset.category || "";
      if (descInput) descInput.value = chip.dataset.description || "";
      if (amountInput) amountInput.focus();
    });
  });
}

function initHistoryModals() {
  const editModal = document.getElementById("editUsageModal");
  const deleteModal = document.getElementById("deleteUsageModal");

  if (editModal) {
    const editForm = document.getElementById("editUsageForm");
    const editAmount = document.getElementById("editAmount");
    const editDate = document.getElementById("editDate");
    const editCategory = document.getElementById("editCategory");
    const editDescription = document.getElementById("editDescription");

    document.querySelectorAll(".js-edit-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        editForm.action = btn.dataset.editUrl;
        editAmount.value = btn.dataset.amount;
        editDate.value = btn.dataset.date;
        editCategory.value = btn.dataset.category;
        editDescription.value = btn.dataset.description || "";
        editModal.classList.add("open");
      });
    });
  }

  if (deleteModal) {
    const deleteForm = document.getElementById("deleteUsageForm");
    const deleteSummary = document.getElementById("deleteRecordSummary");

    document.querySelectorAll(".js-delete-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        deleteForm.action = btn.dataset.deleteUrl;
        deleteSummary.textContent = btn.dataset.summary;
        deleteModal.classList.add("open");
      });
    });
  }

  document.querySelectorAll(".modal-backdrop").forEach((backdrop) => {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) {
        backdrop.classList.remove("open");
      }
    });
    backdrop.querySelectorAll(".js-close-modal").forEach((closeBtn) => {
      closeBtn.addEventListener("click", () => {
        backdrop.classList.remove("open");
      });
    });
  });
}

function initTipCategoryTabs() {
  const tabs = document.querySelectorAll(".js-tip-filter");
  const cards = document.querySelectorAll(".js-tip-card");
  if (!tabs.length || !cards.length) return;

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const filter = tab.dataset.category;

      cards.forEach((card) => {
        if (filter === "all" || card.dataset.category === filter) {
          card.style.display = "flex";
        } else {
          card.style.display = "none";
        }
      });
    });
  });
}
