"""Controller that connects the Qt Designer window (gui.py) to the television and storage."""

from typing import Callable, Optional

from PyQt6.QtCore import QRegularExpression
from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtWidgets import QAbstractItemView, QMainWindow, QMessageBox, QTableWidgetItem

from gui import Ui_MainWindow
from storage import (CHANNELS_FILE, DATABASE_FILE, StorageError, TelevisionDatabase,
                     load_channel_lineup)
from television import InvalidChannelError, SmartTelevision, Television
from validation import parse_channel

SMART_TV_MAX_VOLUME: int = 10
LOG_ROWS_SHOWN: int = 50


class Controller(QMainWindow, Ui_MainWindow):
    """Main window: handles user actions, keeps the screen in sync, and saves data."""

    def __init__(self) -> None:
        """Set up the Designer UI, load stored data, and connect all signals."""
        super().__init__()
        self.setupUi(self)
        startup_message = ""

        lineup: Optional[dict[int, str]] = None
        try:
            lineup = load_channel_lineup(CHANNELS_FILE)
        except StorageError as error:
            startup_message = f"{error} Using default channels."
        self.__television: SmartTelevision = SmartTelevision(lineup, SMART_TV_MAX_VOLUME)

        self.__database: Optional[TelevisionDatabase] = None
        try:
            self.__database = TelevisionDatabase(DATABASE_FILE)
            self.__television.set_favorites(self.__database.load_favorites())
        except StorageError as error:
            self.__database = None
            startup_message = f"{error} History and favorites will not be saved."

        self.progressBarVolume.setRange(Television.MIN_VOLUME, self.__television.max_volume)
        self.lineEditChannel.setPlaceholderText(
            f"{Television.MIN_CHANNEL}-{self.__television.max_channel}")
        self.lineEditChannel.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"\d{0,2}")))
        self.tableWidgetLog.horizontalHeader().setStretchLastSection(True)
        self.tableWidgetLog.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.__tv_only_widgets = [
            self.pushButtonMute, self.pushButtonChannelUp, self.pushButtonChannelDown,
            self.pushButtonVolumeUp, self.pushButtonVolumeDown, self.lineEditChannel,
            self.pushButtonGoToChannel, self.pushButtonPreviousChannel,
            self.pushButtonToggleFavorite, self.comboBoxFavorites,
        ]

        self.pushButtonPower.clicked.connect(self.handle_power)
        self.pushButtonMute.clicked.connect(self.handle_mute)
        self.pushButtonChannelUp.clicked.connect(self.handle_channel_up)
        self.pushButtonChannelDown.clicked.connect(self.handle_channel_down)
        self.pushButtonVolumeUp.clicked.connect(self.handle_volume_up)
        self.pushButtonVolumeDown.clicked.connect(self.handle_volume_down)
        self.pushButtonPreviousChannel.clicked.connect(self.handle_previous_channel)
        self.pushButtonToggleFavorite.clicked.connect(self.handle_toggle_favorite)
        self.pushButtonGoToChannel.clicked.connect(self.handle_go_to_channel)
        self.lineEditChannel.returnPressed.connect(self.handle_go_to_channel)
        self.comboBoxFavorites.activated.connect(self.handle_favorite_selected)
        self.pushButtonClearLog.clicked.connect(self.handle_clear_log)

        self.update_display(startup_message)

    # ---------- event handlers ----------
    def handle_power(self) -> None:
        """Toggle power."""
        self.lineEditChannel.clear()
        self.__run_action("Power", self.__television.power)

    def handle_mute(self) -> None:
        """Toggle mute."""
        self.__run_action("Mute", self.__television.mute)

    def handle_channel_up(self) -> None:
        """Go up one channel."""
        self.__run_action("Channel up", self.__television.channel_up)

    def handle_channel_down(self) -> None:
        """Go down one channel."""
        self.__run_action("Channel down", self.__television.channel_down)

    def handle_volume_up(self) -> None:
        """Raise the volume."""
        self.__run_action("Volume up", self.__television.volume_up)

    def handle_volume_down(self) -> None:
        """Lower the volume."""
        self.__run_action("Volume down", self.__television.volume_down)

    def handle_previous_channel(self) -> None:
        """Switch back to the previously watched channel."""
        self.__run_action("Previous channel", self.__television.recall_previous_channel)

    def handle_toggle_favorite(self) -> None:
        """Add or remove the current channel from the favorites and save them."""
        self.__run_action("Toggle favorite", self.__television.toggle_favorite,
                          save_favorites=True)

    def handle_favorite_selected(self, index: int) -> None:
        """Jump to the favorite chosen in the drop-down.

        Args:
            index: Position of the chosen item in the combo box.
        """
        channel = self.comboBoxFavorites.itemData(index)
        if channel is None:
            return
        self.__run_action("Jump to favorite", lambda: self.__television.set_channel(channel))

    def handle_go_to_channel(self) -> None:
        """Validate the typed channel and switch to it, showing any error on screen."""
        try:
            channel = parse_channel(self.lineEditChannel.text(), Television.MIN_CHANNEL,
                                    self.__television.max_channel)
        except InvalidChannelError as error:
            self.update_display(str(error))
            return
        self.lineEditChannel.clear()
        self.__run_action("Go to channel", lambda: self.__television.set_channel(channel))

    def handle_clear_log(self) -> None:
        """Ask for confirmation, then delete the activity log."""
        if self.__database is None:
            return
        answer = QMessageBox.question(self, "Clear log", "Delete all activity log entries?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.__database.clear_log()
            self.update_display()
        except StorageError as error:
            self.update_display(str(error))

    # ---------- helpers ----------
    def __run_action(self, action: str, operation: Callable[[], None],
                     save_favorites: bool = False) -> None:
        """Run a tv operation, store the result, and refresh the window.

        Args:
            action: Name to record in the activity log.
            operation: The tv method to call.
            save_favorites: Also save the favorites list to the database.
        """
        operation()
        message = ""
        if self.__database is not None:
            try:
                if save_favorites:
                    self.__database.save_favorites(self.__television.favorites)
                self.__database.log_action(action, str(self.__television))
            except StorageError as error:
                message = str(error)
        self.update_display(message)

    def update_display(self, message: str = "") -> None:
        """Redraw the screen, favorites drop-down, log table, and control states.

        Args:
            message: Optional error or info text to show at the bottom.
        """
        tv = self.__television
        self.labelPowerStatus.setText("Power: ON" if tv.is_on else "Power: OFF")
        self.labelChannelNumber.setText(str(tv.channel) if tv.is_on else "--")
        self.labelChannelName.setText(tv.channel_name if tv.is_on else "")
        shown_volume = Television.MIN_VOLUME if tv.is_muted else tv.volume
        self.progressBarVolume.setValue(shown_volume if tv.is_on else Television.MIN_VOLUME)
        self.labelMuted.setText("MUTED" if tv.is_on and tv.is_muted else "")
        self.pushButtonToggleFavorite.setText(
            "★ Unfavorite" if tv.is_on and tv.is_favorite else "☆ Favorite")

        self.comboBoxFavorites.blockSignals(True)
        self.comboBoxFavorites.clear()
        self.comboBoxFavorites.addItem("Choose a favorite...", None)
        for channel in tv.favorites:
            self.comboBoxFavorites.addItem(f"★ {channel} - {tv.name_of(channel)}", channel)
        self.comboBoxFavorites.blockSignals(False)

        for widget in self.__tv_only_widgets:
            widget.setEnabled(tv.is_on)
        self.pushButtonClearLog.setEnabled(self.__database is not None)

        message = self.__refresh_log_table() or message
        self.labelMessage.setText(message)
        self.labelMessage.setStyleSheet("color: red;" if message else "")

    def __refresh_log_table(self) -> str:
        """Fill the activity log table from the database.

        Returns:
            An error message if the log could not be read, otherwise an empty string.
        """
        if self.__database is None:
            return ""
        try:
            rows = self.__database.recent_log(LOG_ROWS_SHOWN)
        except StorageError as error:
            return str(error)
        self.tableWidgetLog.setRowCount(len(rows))
        for row_number, row in enumerate(rows):
            for column_number, value in enumerate(row):
                self.tableWidgetLog.setItem(row_number, column_number, QTableWidgetItem(value))
        return ""
