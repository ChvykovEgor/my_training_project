import os
import sqlite3
import sys, math

from PyQt5 import QtWidgets, QtCore, QtMultimedia
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap
from PIL import Image

from MainWindow import Ui_mainWindow
from ChooseTrainingWidget import Ui_MainWindow
from CreateTrainingWidget import Ui_CreateWindow
from DeleteTrainingWidget import Ui_DeleteWindow
from ChooseGoalWidget1 import Ui_ChooseGoalWindow1
from ChooseGoalWidget2 import Ui_ChooseGoalWindow2
from ChooseTypeWidget import Ui_ChooseTypeWindow
from TrainingTestWiget1 import Ui_TrainingTestWindow1
from AchieveGoalWidget import Ui_AchieveGoalWindow
from TrainingTestWiget2 import Ui_TrainingTestWindow2
from TrainingWindow import Ui_TrainingWindow
from PyQt5.QtWidgets import QApplication, QMainWindow, QFileDialog, QTableWidgetItem, QMessageBox

# заносимая пользователем информация о новой тренировке
new_training_info = [None, None, None, None, None]
now_training_name = None

COEF_DAY1 = [0.5, 0.4, 0.4, 0.3, 0.3]
COEF_DAY2 = [0.6, 0.5, 0.5, 0.4, 0.4]
COEF_DAY3 = [0.7, 0.6, 0.6, 0.5, 0.5]

if hasattr(QtCore.Qt, 'AA_EnableHighDpiScaling'):
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_EnableHighDpiScaling, True)

if hasattr(QtCore.Qt, 'AA_UseHighDpiPixmaps'):
    QtWidgets.QApplication.setAttribute(QtCore.Qt.AA_UseHighDpiPixmaps, True)

is_training = True
training_now = False
num_training = 0
is_preparation = True


class SameNameError(Exception):
    pass


class NoResultError(Exception):
    pass


class MyWidget(QMainWindow, Ui_mainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        [i.clicked.connect(self.new_window) for i in self.buttonGroup.buttons()]

    def new_window(self):
        # открывание окон при нажатии на разные кнопки
        if self.sender().text() == 'Выбрать тренировку':
            self.windowAdmin = ChooseTrainingWidget()
            self.windowAdmin.show()
            self.close()
        elif self.sender().text() == 'Создать тренировку':
            self.windowAdmin = CreateTrainingWidget()
            self.windowAdmin.show()
            self.close()
        else:
            self.windowAdmin = DeleteTrainingWidget()
            self.windowAdmin.show()
            self.close()


class ChooseTrainingWidget(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.search_btn.clicked.connect(self.search)
        self.back_btn.clicked.connect(self.new_window_cancel)

    def search(self):
        # если ничего не найдено, пишем это
        try:
            # ввод текста и выбор упражнений, удовлетворяющих поиску
            input_text = self.search_line.text()
            self.res = self.connection.cursor().execute("""SELECT name FROM Exercises
                WHERE name LIKE ?""", (f'%{input_text.lower()}%',)).fetchall()
            if not self.res:
                raise NoResultError
            # Заполним размеры таблицы
            self.results_table.setColumnCount(1)
            self.results_table.setRowCount(0)
            # Заполняем таблицу элементами
            for i, row in enumerate(self.res):
                self.results_table.setRowCount(
                    self.results_table.rowCount() + 1)
                for j, elem in enumerate(row):
                    pushButton = QtWidgets.QPushButton(elem)
                    pushButton.setStyleSheet("background-color:#3dccc7;\n"
                                             "color: rgb(255, 255, 255);")
                    pushButton.clicked.connect(self.new_window)
                    self.results_table.setCellWidget(
                        i, j, pushButton)
        except NoResultError:
            self.results_table.setColumnCount(1)
            self.results_table.setRowCount(1)
            self.results_table.setItem(0, 0, QTableWidgetItem('Ничего не найдено'))

        # делаем так, чтобы кнопки растягивались по всей таблице
        header = self.results_table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)

    def closeEvent(self, event):
        # При закрытии формы закроем и наше соединение
        # с базой данных
        self.connection.close()

    def new_window(self):
        self.now_training_name = self.sender().text()
        cur = self.connection.cursor()
        day = cur.execute("""SELECT day FROM Exercises
                    WHERE name = ?""", (self.now_training_name,)).fetchone()
        # если день теста, то открываем окно с тестом
        global now_training_name
        now_training_name = self.now_training_name
        if day[0] == 0:
            if cur.execute("""SELECT type FROM Exercises
                    WHERE name = ?""", (self.now_training_name,)).fetchone()[0] == 0:
                self.windowAdmin = TrainingTestWidget1()
                self.windowAdmin.show()
                self.close()
            else:
                self.windowAdmin = TrainingTestWidget2()
                self.windowAdmin.show()
                self.close()
        else:
            self.windowAdmin = TrainingWindow()
            self.windowAdmin.show()
            self.close()

    def new_window_cancel(self):
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return:
            self.search()
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class TrainingTestWidget1(QMainWindow, Ui_TrainingTestWindow1):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.ready_btn.clicked.connect(self.new_window_ok)
        self.back_btn.clicked.connect(self.new_window_cancel)
        self.decorate()

    def new_window_ok(self):
        cur = self.connection.cursor()
        progress = self.repeats_box.value()
        # записываем в бд прогресс
        cur.execute("""UPDATE Exercises
                    SET progress = ? 
                    WHERE name = ?""", (progress, now_training_name))
        goal = cur.execute("""SELECT goal FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        # если вы достигли цели, то просим обновить её
        if progress >= goal:
            cur.execute("""UPDATE Exercises
                                    SET day = ? 
                                    WHERE name = ?""", (0, now_training_name))
            self.connection.commit()
            self.windowAdmin = AchieveGoalWidget()
            self.windowAdmin.show()
            self.close()
        else:
            # если цель не достигнута, то увеличиваем день на 1
            day = (cur.execute("""SELECT day FROM Exercises
                                WHERE name = ?""", (now_training_name,)).fetchone()[0] + 1) % 4
            cur.execute("""UPDATE Exercises
                                SET day = ? 
                                WHERE name = ?""", (day, now_training_name))
            self.connection.commit()
            self.windowAdmin = MyWidget()
            self.windowAdmin.show()
            self.close()

    def new_window_cancel(self):
        self.windowAdmin = ChooseTrainingWidget()
        self.windowAdmin.show()
        self.close()

    def closeEvent(self, event):
        self.connection.close()

    def decorate(self):
        # выводим на экран данные о приложении
        cur = self.connection.cursor()
        picture = cur.execute("""SELECT picture FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        if picture:
            self.picture_label.setPixmap(QPixmap('./Pictures/' + picture))
        self.name_label.setText(now_training_name.capitalize())
        describe = cur.execute("""SELECT describe FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        self.describe_text.setText(describe)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class TrainingTestWidget2(QMainWindow, Ui_TrainingTestWindow2):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.action_btn.clicked.connect(self.action_time)
        self.back_btn.clicked.connect(self.new_window_cancel)
        self.decorate()
        self.is_input_time = False

    def new_window_cancel(self):
        self.windowAdmin = ChooseTrainingWidget()
        self.windowAdmin.show()
        self.close()

    def closeEvent(self, event):
        self.connection.close()

    def decorate(self):
        # выводим на экран данные о приложении
        cur = self.connection.cursor()
        # переводим данные из таймера в секунды и записываем в прогресс
        picture = cur.execute("""SELECT picture FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        if picture:
            self.picture_label.setPixmap(QPixmap('./Pictures/' + picture))
        self.name_label.setText(now_training_name.capitalize())
        describe = cur.execute("""SELECT describe FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        self.describe_text.setText(describe)

    def action_time(self):
        # когда пользователь нажимает на старт кнопка меняется на стоп и начинает идти время
        if self.sender().text() == 'Старт':
            self.action_btn.setText('Стоп')
            self.curr_time = QtCore.QTime(0, 0, 0)
            # если пользователь уже изменил время, то ему сразу предлагают подтвердить его
            input_time = self.timeEdit.time().toString().split(':')
            if input_time != ['00', '00', '00']:
                self.is_input_time = True
                self.secs = input_time[2]
                self.mins = input_time[1]
                self.hours = input_time[0]
                self.dialog_window()
            else:
                self.timer = QtCore.QTimer()
                self.timer.timeout.connect(self.time)
                self.timer.start(1000)
        # когда пользователь нажал на кнопку стоп всплывает новое окно с подтверждением результата
        else:
            self.timer.stop()
            self.dialog_window()

    def dialog_window(self):
        # забираем значение времени из таймера
        test_time = self.curr_time.toString().split(':')
        if not self.is_input_time:
            self.secs = test_time[2]
            self.mins = test_time[1]
            self.hours = test_time[0]
        valid = QMessageBox.question(
            self, '', f"Ваш результат: {self.hours}:{self.mins}:{self.secs}. Сохранить?",
            QMessageBox.Yes, QMessageBox.No)
        if valid == QMessageBox.Yes:
            cur = self.connection.cursor()
            progress = int(self.secs) + int(self.mins) * 60 + int(self.hours) * 3600
            # записываем в бд прогресс
            cur.execute("""UPDATE Exercises
                                        SET progress = ? 
                                        WHERE name = ?""", (progress, now_training_name))
            goal = cur.execute("""SELECT goal FROM Exercises
                                                                WHERE name = ?""", (now_training_name,)).fetchone()[0]
            # если вы достигли цели, то просим обновить её
            if progress >= goal:
                cur.execute("""UPDATE Exercises
                                                    SET day = ? 
                                                    WHERE name = ?""", (0, now_training_name))
                self.connection.commit()
                self.windowAdmin = AchieveGoalWidget()
                self.windowAdmin.show()
                self.close()
            else:
                # если цель не достигнута, то увеличиваем день на 1
                day = (cur.execute("""SELECT day FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0] + 1) % 4
                cur.execute("""UPDATE Exercises
                                            SET day = ? 
                                            WHERE name = ?""", (day, now_training_name))
                self.connection.commit()
                self.windowAdmin = MyWidget()
                self.windowAdmin.show()
                self.close()
        else:
            self.windowAdmin = TrainingTestWidget2()
            self.windowAdmin.show()
            self.close()

    def time(self):
        self.curr_time = self.curr_time.addSecs(1)
        self.timeEdit.setTime(self.curr_time)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class CreateTrainingWidget(QMainWindow, Ui_CreateWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.choose_picture_btn.clicked.connect(self.choose_picture)
        self.buttonBox.accepted.connect(self.new_window_ok)
        self.buttonBox.rejected.connect(self.new_window_cancel)

    def choose_picture(self):
        # выбираем картинку, записываем и записываем её имя в NEW_TRAINING_INFO
        fname = QFileDialog.getOpenFileName(
            self, 'Выбрать картинку', '',
            'Картинка (*.jpg);;Картинка (*.png);;Все файлы (*)')[0]

        # если картинку выбрали, то пишем, что она выбрана
        if fname:
            self.is_picture_label.setText('Изображение выбрано')
            new_training_info[4] = fname

    def new_window_ok(self):
        # если пользователь ввёл название уже сууществующей тренировки, то просим ввести его другое название
        try:
            self.connection = sqlite3.connect("database.db")
            if self.connection.cursor().execute("""SELECT name FROM Exercises
            WHERE name LIKE ?""", (self.name_line.text().lower(),)).fetchall():
                raise SameNameError()
            if not self.name_line.text().strip():
                raise NoResultError()
            # записываем в NEW_TRAINING_INFO введённые данные и открываем новое окно
            new_training_info[0] = self.name_line.text().lower()
            new_training_info[1] = self.describe_line.toPlainText()
            self.windowAdmin = ChooseTypeWidget()
            self.windowAdmin.show()
            self.close()
        except SameNameError:
            self.error_label.setText('Такое название тренировки уже существует. Введите другое название')

        except NoResultError:
            self.error_label.setText('Введите название тренировки')

    def new_window_cancel(self):
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class ChooseTypeWidget(QMainWindow, Ui_ChooseTypeWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.next_btn.clicked.connect(self.new_window_ok)
        self.back_btn.clicked.connect(self.new_window_cancel)

    def new_window_ok(self):
        # в зависимости от выбранного типа упражнения в бд заносится значение
        if self.for_repeat_rbtn.isChecked():
            new_training_info[2] = 0
            self.windowAdmin = ChooseGoalWidget1()
            self.windowAdmin.show()
            self.close()
        else:
            new_training_info[2] = 1
            self.windowAdmin = ChooseGoalWidget2()
            self.windowAdmin.show()
            self.close()

    def new_window_cancel(self):
        self.windowAdmin = CreateTrainingWidget()
        self.windowAdmin.show()
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class ChooseGoalWidget1(QMainWindow, Ui_ChooseGoalWindow1):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.create_btn.clicked.connect(self.create_training)
        self.back_btn.clicked.connect(self.new_window_cancel)
        if training_now:
            self.redefine_btns()

    def create_training(self):
        new_training_info[3] = self.num_of_repeats_box.value()
        global training_now
        if training_now:
            # если пользователю нужно обновить цель, то обновляем
            cur = self.connection.cursor()
            cur.execute("""UPDATE Exercises SET goal = ? WHERE name = ?""", (new_training_info[3], now_training_name))
            day = 0
            cur.execute("""UPDATE Exercises
                                                        SET day = ? 
                                                        WHERE name = ?""", (day, now_training_name))
            training_now = False
        # если нужно создать тренировку
        else:
            # сохраняем картинку в папку
            if new_training_info[4]:
                img = Image.open(new_training_info[4])
                new_training_info[4] = new_training_info[4].split("/")[-1]
                img.save(f'./Pictures/{new_training_info[4]}')
            cur = self.connection.cursor()
            # записываем в бд выбранные значения
            cur.execute("""INSERT INTO Exercises(name,describe,type,goal,picture,day) VALUES (?, ?, ?, ?, ?, 0)""",
                        (new_training_info[0], new_training_info[1], new_training_info[2], new_training_info[3],
                         new_training_info[4]))
        self.connection.commit()
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()

    def new_window_cancel(self):
        self.windowAdmin = ChooseTypeWidget()
        self.windowAdmin.show()
        self.close()

    def closeEvent(self, event):
        self.connection.close()

    # если пользователь зашёл сюда из окна достижения цели, то изменяем кнопки
    def redefine_btns(self):
        self.create_btn.setText('Выбрать')
        self.back_btn.setEnabled(False)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class ChooseGoalWidget2(QMainWindow, Ui_ChooseGoalWindow2):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.create_btmn.clicked.connect(self.create_training)
        self.back_btn.clicked.connect(self.new_window_cancel)
        if training_now:
            self.redefine_btns()

    def create_training(self):
        # если пользователь выбрал не секунды, то мы переводим время в секунды
        num_time = self.num_of_time_box.value()
        type_time = self.choose_time_type.currentText()
        if type_time != 'секунд':
            num_time = self.translate_time(num_time, type_time)
        new_training_info[3] = num_time
        global training_now
        if training_now:
            cur = self.connection.cursor()
            cur.execute("""UPDATE Exercises SET goal = ? WHERE name = ?""", (new_training_info[3], now_training_name))
            day = 0
            cur.execute("""UPDATE Exercises
                                                        SET day = ? 
                                                        WHERE name = ?""", (day, now_training_name))
            training_now = False
        else:
            # сохраняем картинку в папку
            if new_training_info[4]:
                img = Image.open(new_training_info[4])
                new_training_info[4] = new_training_info[4].split("/")[-1]
                img.save(f'./Pictures/{new_training_info[4]}')
            cur = self.connection.cursor()
            cur.execute("INSERT INTO Exercises(name,describe,type,goal,picture,day) VALUES (?, ?, ?, ?, ?, 0)",
                        (new_training_info[0], new_training_info[1], new_training_info[2], new_training_info[3],
                         new_training_info[4]))
        self.connection.commit()
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()

    def translate_time(self, num_time, type_time):
        if type_time == 'минут':
            return num_time * 60
        else:
            return num_time * 3600

    def new_window_cancel(self):
        self.windowAdmin = ChooseTypeWidget()
        self.windowAdmin.show()
        self.close()

    def closeEvent(self, event):
        self.connection.close()

    def redefine_btns(self):
        self.create_btmn.setText('Выбрать')
        self.back_btn.setEnabled(False)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()


class AchieveGoalWidget(QMainWindow, Ui_AchieveGoalWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.ok_btn.clicked.connect(self.new_window)

    def new_window(self):
        global training_now
        training_now = True
        cur = self.connection.cursor()
        if cur.execute("""SELECT type FROM Exercises
         WHERE name = ?""", (now_training_name,)).fetchone()[0] == 0:
            self.windowAdmin = ChooseGoalWidget1()
            self.windowAdmin.show()
            self.close()
        else:
            self.windowAdmin = ChooseGoalWidget2()
            self.windowAdmin.show()
            self.close()

    def closeEvent(self, event):
        self.connection.close()


class DeleteTrainingWidget(QMainWindow, Ui_DeleteWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.connection = sqlite3.connect("database.db")
        self.search_btn.clicked.connect(self.search)
        self.back_btn.clicked.connect(self.new_window_cancel)

    def search(self):
        # если ничего не найдено, пишем это
        try:
            # ввод текста и выбор упражнений, удовлетворяющих поиску
            input_text = self.search_line.text()
            self.res = self.connection.cursor().execute("""SELECT name FROM Exercises
                        WHERE name LIKE ?""", (f'%{input_text.lower()}%',)).fetchall()
            if not self.res:
                raise NoResultError
            # Заполним размеры таблицы
            self.results_table.setColumnCount(1)
            self.results_table.setRowCount(0)
            # Заполняем таблицу элементами
            for i, row in enumerate(self.res):
                self.results_table.setRowCount(
                    self.results_table.rowCount() + 1)
                for j, elem in enumerate(row):
                    pushButton = QtWidgets.QPushButton(elem)
                    pushButton.setStyleSheet("background-color:#3dccc7;\n"
                                             "color: rgb(255, 255, 255);")
                    pushButton.clicked.connect(self.delete_elem)
                    self.results_table.setCellWidget(
                        i, j, pushButton)
        except NoResultError:
            self.results_table.setColumnCount(1)
            self.results_table.setRowCount(1)
            self.results_table.setItem(0, 0, QTableWidgetItem('Ничего не найдено'))

        # делаем так, чтобы кнопки растягивались по всей таблице
        header = self.results_table.horizontalHeader()
        header.setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)

    def closeEvent(self, event):
        # При закрытии формы закроем и наше соединение
        # с базой данных
        self.connection.close()

    def delete_elem(self):
        # Спрашиваем у пользователя подтверждение на удаление элементов
        valid = QMessageBox.question(
            self, '', "Вы действительно хотите удалить тренировку " + self.sender().text(),
            QMessageBox.Yes, QMessageBox.No)
        # Если пользователь ответил утвердительно, удаляем элементы.
        # Не забываем зафиксировать изменения
        if valid == QMessageBox.Yes:
            cur = self.connection.cursor()
            picture = cur.execute("""SELECT picture FROM Exercises
                        WHERE name LIKE ?""", (self.sender().text(),)).fetchone()[0]
            if picture:
                path = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'Pictures/' + picture)
                os.remove(path)
            cur.execute("DELETE FROM Exercises WHERE name LIKE ?", (self.sender().text(),))
            self.connection.commit()
            self.windowAdmin = DeleteTrainingWidget()
            self.windowAdmin.show()
            self.close()

    def new_window_cancel(self):
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.new_window_cancel()
        if event.key() == Qt.Key_Return:
            self.search()


class TrainingWindow(QMainWindow, Ui_TrainingWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.music()
        self.connection = sqlite3.connect("database.db")
        self.ok_btn.clicked.connect(self.ok)
        self.decorate()
        # в зависимости от типа тренировки запускаем её
        if not self.check_type():
            self.start_training_0()
        else:
            if is_preparation:
                self.preparation()
            else:
                self.start_training_1()

    def check_type(self):
        self.connection = sqlite3.connect("database.db")
        return self.connection.cursor().execute("""SELECT type FROM Exercises
                        WHERE name LIKE ?""", (now_training_name,)).fetchone()[0]

    def start_training_0(self):
        # делаем невидимым таймер
        self.timeEdit.hide()
        search = self.connection.cursor().execute("""SELECT day, progress FROM Exercises
                        WHERE name LIKE ?""", (now_training_name,)).fetchall()[0]
        # узнаём день и прогресс текущей тренровки
        self.day = search[0]
        self.progress = search[1]
        self.brake_time = (self.progress // 10 + 1) * 30
        text = 'Выполните повторений: '
        # в зависимости от дня выводим количество повторений, которые нужно сделать
        if self.day == 1:
            self.what_do_label.setText(text + str(math.ceil(self.progress * COEF_DAY1[num_training])))
        elif self.day == 2:
            self.what_do_label.setText(text + str(math.ceil(self.progress * COEF_DAY2[num_training])))
        else:
            self.what_do_label.setText(text + str(math.ceil(self.progress * COEF_DAY3[num_training])))

    def start_training_1(self):
        # узнаём день и прогресс текущей тренровки
        text = 'Выполняйте упражнение пока не истечёт время'
        self.what_do_label.setText(text)
        search = self.connection.cursor().execute("""SELECT day, progress FROM Exercises
                                                WHERE name LIKE ?""", (now_training_name,)).fetchall()[0]
        self.day = search[0]
        self.progress = search[1]
        self.brake_time = (self.progress // 600 + 1) * 30
        if self.day == 1:
            exercise_time = math.ceil(self.progress * COEF_DAY1[num_training])
        elif self.day == 2:
            exercise_time = math.ceil(self.progress * COEF_DAY2[num_training])
        else:
            exercise_time = math.ceil(self.progress * COEF_DAY2[num_training])
        self.curr_time = QtCore.QTime(exercise_time // 3600, exercise_time // 60 % 60, exercise_time % 60)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.time)
        self.timer.start(1000)

    def brake(self):
        # показываем таймер
        if num_training == 4:
            self.finish()
        else:
            self.timeEdit.show()
            self.what_do_label.setText('Отдых')
            # высчитываем время перерыва
            self.curr_time = QtCore.QTime(self.brake_time // 3600, self.brake_time // 60 % 60, self.brake_time % 60)
            self.timer = QtCore.QTimer()
            self.timer.timeout.connect(self.time)
            self.timer.start(1000)

    def preparation(self):
        global is_preparation
        global num_training
        global is_training
        search = self.connection.cursor().execute("""SELECT day, progress FROM Exercises
                                        WHERE name LIKE ?""", (now_training_name,)).fetchall()[0]
        is_preparation = False
        self.day = search[0]
        self.progress = search[1]
        self.brake_time = (self.progress // 60 + 1) * 30
        self.what_do_label.setText('Подготовка')
        is_training = False
        # высчитываем время подготовки
        self.curr_time = QtCore.QTime(0, 0, 15)
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.time)
        self.timer.start(1000)

    def time(self):
        global num_training
        global is_training
        self.curr_time = self.curr_time.addSecs(-1)
        self.timeEdit.setTime(self.curr_time)
        if self.curr_time.toString() == '00:00:00':
            self.player.stop()
            if not self.check_type():
                num_training += 1
                is_training = True
                self.windowAdmin = TrainingWindow()
                self.windowAdmin.show()
                self.close()
            else:
                if is_preparation:
                    self.start_training_1()
                else:
                    if is_training:
                        is_training = False
                        self.brake()
                    else:
                        is_training = True
                        num_training += 1
                        self.windowAdmin = TrainingWindow()
                        self.windowAdmin.show()
                        self.close()

        if self.curr_time.toString() == '00:00:04':
            self.player.play()

    def ok(self):
        global num_training
        global is_training
        if self.check_type():
            self.timer.stop()
            self.player.stop()
        if is_training:
            is_training = False
            self.brake()
        else:
            is_training = True
            num_training += 1
            if num_training > 4:
                self.finish()
            else:
                self.windowAdmin = TrainingWindow()
                self.windowAdmin.show()
                self.close()

    def closeEvent(self, event):
        self.connection.close()

    def decorate(self):
        # выводим на экран данные о приложении
        cur = self.connection.cursor()
        picture = cur.execute("""SELECT picture FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        if picture:
            self.picture_label.setPixmap(QPixmap('./Pictures/' + picture))
        else:
            self.picture_label.setPixmap(QPixmap())
        self.name_label.setText(now_training_name.capitalize())
        describe = cur.execute("""SELECT describe FROM Exercises
                                            WHERE name = ?""", (now_training_name,)).fetchone()[0]
        self.describe_text.setText(describe)

    def music(self):
        media = QtCore.QUrl.fromLocalFile('./countdown.mp3')
        content = QtMultimedia.QMediaContent(media)
        self.player = QtMultimedia.QMediaPlayer()
        self.player.setMedia(content)

    def finish(self):
        global num_training
        global is_preparation
        is_preparation = True
        num_training = 0
        cur = self.connection.cursor()
        day = (cur.execute("""SELECT day FROM Exercises
                                        WHERE name = ?""", (now_training_name,)).fetchone()[0] + 1) % 4
        cur.execute("""UPDATE Exercises
                                    SET day = ? 
                                    WHERE name = ?""", (day, now_training_name))
        self.connection.commit()
        self.windowAdmin = MyWidget()
        self.windowAdmin.show()
        self.close()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    ex = MyWidget()
    ex.show()
    sys.exit(app.exec_())
