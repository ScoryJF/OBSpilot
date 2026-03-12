"""Navigateur web intégré avec onglets."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLineEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)


class BrowserNavBar(QWidget):
    """Barre de navigation : Back, Forward, Reload, URL."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)

        self.back_btn = QPushButton("◀")
        self.forward_btn = QPushButton("▶")
        self.reload_btn = QPushButton("⟳")
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Entrer une URL...")

        for btn in (self.back_btn, self.forward_btn, self.reload_btn):
            btn.setFixedWidth(30)
            btn.setStyleSheet("QPushButton { background: #333; color: white; border: none; }")
            layout.addWidget(btn)

        self.url_bar.setStyleSheet(
            "QLineEdit { background: #222; color: white; border: 1px solid #555; padding: 4px; }"
        )
        layout.addWidget(self.url_bar)


class BrowserWidget(QWidget):
    """Navigateur à onglets basé sur QWebEngineView."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background-color: #1a1a1a;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self._nav_bar = BrowserNavBar()
        layout.addWidget(self._nav_bar)

        self._tabs = QTabWidget()
        self._tabs.setTabsClosable(True)
        self._tabs.setMovable(True)
        self._tabs.tabCloseRequested.connect(self._close_tab)
        self._tabs.currentChanged.connect(self._on_tab_changed)
        self._tabs.setStyleSheet("""
            QTabWidget::pane { border: none; }
            QTabBar::tab {
                background: #333; color: #ccc; padding: 6px 12px;
                border: none; margin-right: 1px;
            }
            QTabBar::tab:selected { background: #555; color: white; }
        """)
        layout.addWidget(self._tabs)

        self._nav_bar.back_btn.clicked.connect(self._go_back)
        self._nav_bar.forward_btn.clicked.connect(self._go_forward)
        self._nav_bar.reload_btn.clicked.connect(self._reload)
        self._nav_bar.url_bar.returnPressed.connect(self._navigate_to_url)

        self._nav_visible = True
        self._device_viewport_width: int | None = None
        self.add_tab("https://www.google.com")

    def add_tab(self, url: str = "about:blank") -> QWebEngineView:
        view = QWebEngineView()
        view.setUrl(QUrl(url))
        view.titleChanged.connect(lambda title, v=view: self._update_tab_title(v, title))
        view.urlChanged.connect(lambda qurl: self._update_url_bar(qurl))
        idx = self._tabs.addTab(view, "Nouvel onglet")
        self._tabs.setCurrentIndex(idx)
        return view

    def _current_view(self) -> QWebEngineView | None:
        w = self._tabs.currentWidget()
        return w if isinstance(w, QWebEngineView) else None

    def _close_tab(self, index: int):
        if self._tabs.count() <= 1:
            return
        widget = self._tabs.widget(index)
        self._tabs.removeTab(index)
        if widget:
            widget.deleteLater()

    def _on_tab_changed(self, index: int):
        view = self._current_view()
        if view:
            self._nav_bar.url_bar.setText(view.url().toString())

    def _update_tab_title(self, view: QWebEngineView, title: str):
        idx = self._tabs.indexOf(view)
        if idx >= 0:
            display = title[:20] + "…" if len(title) > 20 else title
            self._tabs.setTabText(idx, display)

    def _update_url_bar(self, qurl: QUrl):
        view = self._current_view()
        if view and view.url() == qurl:
            self._nav_bar.url_bar.setText(qurl.toString())

    def _navigate_to_url(self):
        text = self._nav_bar.url_bar.text().strip()
        if not text:
            return
        if not text.startswith(("http://", "https://", "about:")):
            text = "https://" + text
        view = self._current_view()
        if view:
            view.setUrl(QUrl(text))

    def _go_back(self):
        view = self._current_view()
        if view:
            view.back()

    def _go_forward(self):
        view = self._current_view()
        if view:
            view.forward()

    def _reload(self):
        view = self._current_view()
        if view:
            view.reload()

    def toggle_nav_bar(self):
        self._nav_visible = not self._nav_visible
        self._nav_bar.setVisible(self._nav_visible)

    def navigate_to(self, url: str):
        view = self._current_view()
        if view:
            view.setUrl(QUrl(url))
            self._nav_bar.url_bar.setText(url)

    # -- Simulation viewport -----------------------------------------------

    def set_device_viewport(self, width: int | None):
        """Simule un viewport de *width* px via le zoom du WebEngine.

        - Mobile 375 → zoom in (on voit le layout mobile en grand)
        - PC 1920   → zoom out (le site rend à 1920px, compressé pour tenir)
        - None      → zoom 1.0 (taille native du widget)
        """
        self._device_viewport_width = width
        self._apply_device_zoom()

    def _apply_device_zoom(self):
        if self._device_viewport_width is None:
            factor = 1.0
        else:
            actual = self._tabs.width()
            if actual > 0:
                factor = actual / self._device_viewport_width
            else:
                factor = 1.0
        for i in range(self._tabs.count()):
            view = self._tabs.widget(i)
            if isinstance(view, QWebEngineView):
                view.setZoomFactor(factor)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self._device_viewport_width is not None:
            self._apply_device_zoom()

    def keyPressEvent(self, event):
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_T:
                self.add_tab()
                return
            if event.key() == Qt.Key.Key_W:
                self._close_tab(self._tabs.currentIndex())
                return
        super().keyPressEvent(event)
