# Magnyfier v1.0.0
# ===================
# Created by FractalScripts





import numpy
import sys
sys.modules['numpy'] = numpy

import configparser
import configupdater

import pygame as pg
import tkinter as tk

import threading

import subprocess
import win32gui
import win32con
import win32ui
import ctypes

import keyboard
import mouse

import PIL as pil
import mss
import os

import PyQt6.QtWidgets as qtWidgets
import PyQt6.QtCore as qtCore
import PyQt6.QtGui as qtGui

from PIL import Image, ImageOps



# Var setup
run = True
zoomed = True
heldZoom = False
showing = False
keypress = False
dragging = False
ogPos = (0, 0)
ogWinPos = (0, 0, 0, 0)
traySet = False
paused = False

app = None

config = configparser.ConfigParser()



# Tools
def getRelativeFile(path = ""): # Get relative file path when inside bundle
    if getattr(sys, 'frozen', False):
        # Running in a PyInstaller bundle
        script_dir = os.path.dirname(sys.executable)
    else:
        # Running in a normal Python environment
        script_dir = os.path.dirname(os.path.abspath(__file__))
    if path == "": # Get absolute path
        absPath = script_dir
    else:
        absPath = os.path.join(script_dir, path)
    return absPath

def icoInvert(icopath, savepath): # Image inversion
    with Image.open(icopath).convert('RGBA') as img:
        r, g, b, a = img.split() # Split into channels

        rgb_image = Image.merge('RGB', (r, g, b)) # Merge only colors
        inverted_rgb = ImageOps.invert(rgb_image) # Invert

        r_inv, g_inv, b_inv = inverted_rgb.split() # Split inverted image into channels

        inverted_image = Image.merge('RGBA', (r_inv, g_inv, b_inv, a)) # Merge inverted channels with original alpha channel

        inverted_image.save(savepath, format="ICO", sizes=[inverted_image.size]) # Save image
# Tools End



def setVars(startup: bool = False):
    global fps, scale, screenSize, keybind, useHeld, heldKeybind, trackMouse, snapMouse, noFrame, clickthough, aot, offset, iconInvert, iconPath, trayText, editor, liveUpdate

    config.read(getRelativeFile("config.ini"))
    con = config["Configuration"]
    ico = config["Tray Icon"]

    if con.getboolean("Use Defaults"):
        fps = 120
        scale = 1.5
        if startup:
            screenSize = (300, 300)
        keybind = "win+alt+="
        useHeld = True
        heldKeybind = "alt+-"
        trackMouse = True
        snapMouse = True
        noFrame = True
        clickthough = True
        aot = True
        offset = 8, 31

        iconInvert = False
        iconPath = "ico/icon1.ico"
        trayText = "Magnyfie"
        
        editor = "notepad.exe"

        liveUpdate = True
    else:
        fps = con.getint("FPS")
        scale = float(con["Zoom Scale"])
        if startup:
            screenSize = tuple(con["Default Screen Size"].replace(" ", "").split("x"))
            screenSize = (int(screenSize[0]), int(screenSize[1]))
        keybind = con["Toggle Keybind"].replace(" ", "")
        useHeld = con.getboolean("Use Held Keybind")
        heldKeybind = con["Held Keybind"].replace(" ", "")
        trackMouse = con.getboolean("Track the Mouse")
        snapMouse = con.getboolean("Attach Window to Mouse")
        noFrame = con.getboolean("No Border")
        clickthough = con.getboolean("Clickthough")
        aot = con.getboolean("Stay On Top of Other Windows")
        offset = tuple(con["Border Offset"].replace(" ", "").split("x"))
        offset = (int(offset[0]), int(offset[1]))

        iconInvert = ico.getboolean("Invert Icon")
        iconPath = ico["Icon Path"]
        trayText = ico["Icon Tooltip"]

        editor = config["System Editor"]["Editor"]

        liveUpdate = con.getboolean("Update Configuration File in Real Time")

def quitApp(): # Quit
    global run
    run = False

def SetWindowDisplayAffinity(input, input2):
    ctypes.windll.user32.SetWindowDisplayAffinity(input, input2) # Exclude from self

def screenCreate(size): # Screen parameters
    global screen

    flags = pg.HWSURFACE | pg.DOUBLEBUF | pg.RESIZABLE # Set base flags

    if noFrame:
        flags |= pg.NOFRAME # Conditional flags

    screen = pg.display.set_mode(
        size, flags
    ) # Create window

def windowSetup(): # Setup window
    global screen, screenSize

    pg.init()

    # Screen creation
    screenCreate(screenSize)

    pg.display.set_caption("Magnyfie")

def openConfig(): # Open configuration file
    configPath = getRelativeFile("config.ini")
    try:
        subprocess.Popen([editor, configPath]) # Open config with editor
    except Exception as e:
        print(f"Failed to open editor '{editor}'. Error: {e}") # Print error

def bool2YN(input):
    if bool(input):
        return "Yes"
    else:
        return "No"

def configWrite(in1, in2, value): # Write values to config
    updater = configupdater.ConfigUpdater()
    updater.read(getRelativeFile("config.ini")) # Get file as updater
    if isinstance(value, bool):
        value = bool2YN(value)
    updater[in1][in2] = str(value) # Write to local copy
    with open(getRelativeFile("config.ini"), "w") as configFile: # Overwrite to config.ini
        updater.write(configFile)

def traySetup(updateNames: bool = False): # Set up system tray icon
    global traySet, iconPath, app, zoomMenu, trayMenu, magAction, holdAction, trackAction, attachAction, noframeAction, clickthoughAction, aotAction
    if not traySet:
        traySet = True
        app = qtWidgets.QApplication(sys.argv)  # Create application instance
        trayFile = getRelativeFile(iconPath) # Get icon path

        if iconInvert: # Invert icon if enabled
            icoInvert(trayFile, getRelativeFile("inverted.ico"))
            icon = "inverted.ico"
        else:
            icon = trayFile
        
        icon = getRelativeFile(icon)
        trayIcon = qtWidgets.QSystemTrayIcon(qtGui.QIcon(icon), parent=app) # Set icon and tooltip
        trayIcon.setToolTip(trayText)

        # Menu setup
        trayMenu = qtWidgets.QMenu()
        magAction = qtGui.QAction(f"Show Magnifier {keybind}", trayMenu)
        holdAction = qtGui.QAction(f"Use Held Keybind ({heldKeybind})", trayMenu)
        trackAction = qtGui.QAction("Track Mouse", trayMenu)
        attachAction = qtGui.QAction("Attach to Mouse", trayMenu)
        noframeAction = qtGui.QAction("No Border", trayMenu)
        clickthoughAction = qtGui.QAction("Clickthough", trayMenu)
        aotAction = qtGui.QAction("Always on Top", trayMenu)
        configAction = qtGui.QAction("Open Configuration File", trayMenu)
        exitAction = qtGui.QAction("Exit", trayMenu)

        # Submenu setup
        zoomMenu = qtWidgets.QMenu(f"Zoom Level: {round(scale*100)}%")
        upZoom = qtGui.QAction("+25%", zoomMenu)
        downZoom = qtGui.QAction("-25%", zoomMenu)
        zoom100 = qtGui.QAction("100%", zoomMenu)
        zoom150 = qtGui.QAction("150%", zoomMenu)
        zoom200 = qtGui.QAction("200%", zoomMenu)
        zoom250 = qtGui.QAction("250%", zoomMenu)
        zoom300 = qtGui.QAction("300%", zoomMenu)

        zoomMenu.addAction(upZoom)
        zoomMenu.addAction(downZoom)
        zoomMenu.addSeparator()
        zoomMenu.addAction(zoom100)
        zoomMenu.addAction(zoom150)
        zoomMenu.addAction(zoom200)
        zoomMenu.addAction(zoom250)
        zoomMenu.addAction(zoom300)

        # Menu actions
        trayMenu.addAction(magAction)
        trayMenu.addMenu(zoomMenu)
        trayMenu.addAction(holdAction)
        trayMenu.addAction(trackAction)
        trayMenu.addAction(attachAction)
        trayMenu.addAction(noframeAction)
        trayMenu.addAction(clickthoughAction)
        trayMenu.addAction(aotAction)
        trayMenu.addSeparator()
        trayMenu.addAction(configAction)
        trayMenu.addSeparator()
        trayMenu.addAction(exitAction)

        magAction.setCheckable(True)
        magAction.setChecked(zoomed)
        holdAction.setCheckable(True)
        holdAction.setChecked(useHeld)
        trackAction.setCheckable(True)
        trackAction.setChecked(trackMouse)
        attachAction.setCheckable(True)
        attachAction.setChecked(snapMouse)
        noframeAction.setCheckable(True)
        noframeAction.setChecked(noFrame)
        clickthoughAction.setCheckable(True)
        clickthoughAction.setChecked(clickthough)
        aotAction.setCheckable(True)
        aotAction.setChecked(aot)

        # Set Menu
        trayIcon.setContextMenu(trayMenu)

        # Actions
            
        def func_magAction():
            toggleZoom()

        def func_holdAction():
            configWrite("Configuration", "Use Held Keybind", not useHeld)

        def func_trackAction():
            configWrite("Configuration", "Track the Mouse", not trackMouse)

        def func_attachAction():
            configWrite("Configuration", "Attach Window to Mouse", not snapMouse)

        def func_noframeAction():
            configWrite("Configuration", "No Border", not noFrame)
            screenCreate(screenSize)

        def func_clickthoughAction():
            configWrite("Configuration", "Clickthough", not clickthough)

        def func_aotAction():
            configWrite("Configuration", "Stay On Top of Other Windows", not aot)

        def func_configAction():
            openConfig()

        def func_exitAction():
            quitApp()

        def func_upZoom():
            configWrite("Configuration", "Zoom Scale", scale + 0.25)

        def func_downZoom():
            if not scale - 0.5 <= 0:
                configWrite("Configuration", "Zoom Scale", scale - 0.25)

        def func_zoom100():
            configWrite("Configuration", "Zoom Scale", 1)

        def func_zoom150():
            configWrite("Configuration", "Zoom Scale", 1.5)

        def func_zoom200():
            configWrite("Configuration", "Zoom Scale", 2)

        def func_zoom250():
            configWrite("Configuration", "Zoom Scale", 2.5)

        def func_zoom300():
            configWrite("Configuration", "Zoom Scale", 3)

        

        # Connect actions
        magAction.triggered.connect(func_magAction)
        holdAction.triggered.connect(func_holdAction)
        trackAction.triggered.connect(func_trackAction)
        attachAction.triggered.connect(func_attachAction)
        noframeAction.triggered.connect(func_noframeAction)
        clickthoughAction.triggered.connect(func_clickthoughAction)
        aotAction.triggered.connect(func_aotAction)
        configAction.triggered.connect(func_configAction)
        exitAction.triggered.connect(func_exitAction)

        upZoom.triggered.connect(func_upZoom)
        downZoom.triggered.connect(func_downZoom)
        zoom100.triggered.connect(func_zoom100)
        zoom150.triggered.connect(func_zoom150)
        zoom200.triggered.connect(func_zoom200)
        zoom250.triggered.connect(func_zoom250)
        zoom300.triggered.connect(func_zoom300)

        # Show tray icon
        trayIcon.show()

        # Pause on menu open

        def onTrayClick(reason):
            global paused
            if reason == qtWidgets.QSystemTrayIcon.ActivationReason.Context:
                paused = True  # Pause pygame
            elif reason == qtWidgets.QSystemTrayIcon.ActivationReason.Trigger:
                toggleZoom()  # Click to hide

        trayIcon.activated.connect(onTrayClick) # Connect On Open

        # When tray is closed
        def onMenuClosed():
            global paused
            paused = False  # Resume pygame

        trayMenu.aboutToHide.connect(onMenuClosed) # Connect On Close
    
    if updateNames:
        if magAction.text() != f"Show Magnifier {keybind}":
            magAction.setText(f"Show Magnifier {keybind}")
        if holdAction.text() != f"Use Held Keybind ({heldKeybind})":
            holdAction.setText(f"Use Held Keybind ({heldKeybind})")
        if zoomMenu.title() != f"Zoom Level: {round(scale*100)}%":
            zoomMenu.setTitle(f"Zoom Level: {round(scale*100)}%")
        magAction.setChecked(zoomed)
        holdAction.setChecked(useHeld)
        trackAction.setChecked(trackMouse)
        attachAction.setChecked(snapMouse)
        noframeAction.setChecked(noFrame)
        clickthoughAction.setChecked(clickthough)
        aotAction.setChecked(aot)

def getCapturePosition(): # Get screen capture coordinates
    output = (0, 0)

    if trackMouse:
        output = (round(mouse.get_position()[0]-(screenSize[0]/2)), round(mouse.get_position()[1]-(screenSize[1]/2))) # Calculate mouse pos
    else:
        pos = win32gui.GetWindowRect(hwnd) # Get window pos
        output = (pos[0], pos[1])
    
    if not noFrame:
        output = (output[0]+offset[0], output[1]+offset[1])

    return output

def screenCapture():
    global cleanImg, screenSize

    # Capture

    DCscreen = win32gui.GetDC(0) # Get desktop window
    DTdc = win32ui.CreateDCFromHandle(DCscreen) # Get device context of desktop window
    memDC = DTdc.CreateCompatibleDC() # Create memory

    bitmap = win32ui.CreateBitmap() # Create a bitmap
    bitmap.CreateCompatibleBitmap(DTdc, screenSize[0], screenSize[1]) # Size bitmap
    memDC.SelectObject(bitmap) # Set bitmap to memory

    win32gui.BitBlt(
        memDC.GetHandleOutput(), 0, 0, screenSize[0], screenSize[1],
        DTdc.GetHandleOutput(), getCapturePosition()[0], getCapturePosition()[1],
        win32con.SRCCOPY
    ) # Capture screen and input to memory
    
    bmpInfo = bitmap.GetInfo() # Get bitmap info
    bmpStr = bitmap.GetBitmapBits(True) # Extract bits
    cleanImg = Image.frombuffer(
        "RGB",
        (bmpInfo["bmWidth"], bmpInfo["bmHeight"]),
        bmpStr, "raw", "BGRX", 0, 1
    ) # Create clean image

    # Clear resources
    memDC.DeleteDC()
    win32gui.ReleaseDC(0, DCscreen)
    win32gui.DeleteObject(bitmap.GetHandle())

def imageProccessing():
    magImg = cleanImg.resize((round(screenSize[0]*scale), round(screenSize[1]*scale)), Image.NEAREST) # Scale image
    procImg = magImg.tobytes() # Create pygame compatible data
    pgImg = pg.image.frombuffer(procImg,
                                (round(screenSize[0]*scale), round(screenSize[1]*scale)),
                                "RGB") # Create pygame image
    screen.blit(pgImg, ((((round(screenSize[0]*scale))-screenSize[0])/2)*-1, (((round(screenSize[1]*scale))-screenSize[1])/2)*-1)) # Draw image

def setClickthough():
    if clickthough:
        currentStyle = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE) # Get current style
        newStyle = currentStyle | win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT # Modify current style
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, newStyle) # Apply current style
    else:
        currentStyle = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        newStyle = currentStyle & ~win32con.WS_EX_TRANSPARENT 
        win32gui.SetWindowLong(hwnd, win32con.GWL_EXSTYLE, newStyle)

def setAlwaysOnTop():
    global aot
    if aot:
        win32gui.SetWindowPos(
            hwnd,
            win32con.HWND_TOPMOST,
            0, 0, 0, 0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE # Ignore 0, 0, 0, 0
        ) # Set to always on top
    else:
        win32gui.SetWindowPos(
            hwnd,
            win32con.HWND_NOTOPMOST,
            0, 0, 0, 0,
            win32con.SWP_NOMOVE | win32con.SWP_NOSIZE # Ignore 0, 0, 0, 0
        ) # Set to not always on top

def gatherSysInfo():
    global displaySize, hwnd, screenSize

    tkroot = tk.Tk()
    displaySize = (tkroot.winfo_width(), tkroot.winfo_height()) # Get display size
    tkroot.destroy()

    hwnd = pg.display.get_wm_info()['window'] # Get window ID

    screenSize = screen.get_size() # Get screen size

def sysSequence():
    screenCapture()
    imageProccessing()

def toggleZoom(): # Toggle zoom variable
    global zoomed
    if zoomed:
        zoomed = False
    else:
        zoomed = True


def keybindLogic():
    global zoomed, heldZoom, showing, keybind, heldKeybind, keypress
    if keyboard.is_pressed(keybind): # Toggle keybind
        if not keypress:
            keypress = True
            toggleZoom()
            heldZoom = False
    elif keyboard.is_pressed(heldKeybind) and useHeld: # Hold keybind
        zoomed = True
        heldZoom = True
    else:
        keypress = False
        if heldZoom:
            heldZoom = False
            zoomed = False
    
    if zoomed: # Window visibility logic
        if not showing:
            showing = True
            win32gui.ShowWindow(hwnd, win32con.SW_SHOW)
            screenCreate(screenSize) # Refresh the screen
    else:
        if showing:
            showing = False
            win32gui.ShowWindow(hwnd, win32con.SW_HIDE)

def dragWindow():
    global snapMouse, dragging, ogPos, ogWinPos
    if snapMouse:
        winPosx = mouse.get_position()[0] - round(screen.get_width()/2) # Calculate mouse position
        winPosy = mouse.get_position()[1] - round(screen.get_height()/2)

        win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_NOTOPMOST,
                winPosx, winPosy, # Set position
                0, 0,
                win32con.SWP_NOZORDER | win32con.SWP_NOSIZE # Ignore size and z order
            ) # Set window position
    else:
        if pg.mouse.get_pressed()[0] and pg.mouse.get_focused and (not clickthough):
            if not dragging:
                dragging = True
                ogPos = mouse.get_position() # Set og values
                ogWinPos = win32gui.GetWindowRect(hwnd)

            difference = (mouse.get_position()[0]-ogPos[0], mouse.get_position()[1]-ogPos[1]) # Calculate difference

            win32gui.SetWindowPos(
                hwnd,
                win32con.HWND_NOTOPMOST,
                ogWinPos[0]+difference[0], ogWinPos[1]+difference[1], # Add difference
                0, 0,
                win32con.SWP_NOZORDER | win32con.SWP_NOSIZE # Ignore size and z order
            ) # Set window position
        else:
            dragging = False
            ogPos = (0, 0)
            ogWinPos = (0, 0, 0, 0)

def trayThread(): # Separate tray icon thread
    app.exec()

def mainLoop():
    global paused, run, screenSize

    if paused: # Pause pygame so menu can run
        app.processEvents()
        pg.time.wait(10)
        return

    screen.fill(("#000000")) # Background

    sysSequence()
    keybindLogic()
    setClickthough()
    setAlwaysOnTop()
    dragWindow()
    traySetup(True)

    for event in pg.event.get(): # Inputs and Quit
        if event.type == pg.QUIT:
            run = False
        
        if event.type == pg.VIDEORESIZE: # Resizing
            screenSize = (event.w, event.h)
            screenCreate(screenSize)
            gatherSysInfo()

    if liveUpdate:
        setVars()

    pg.display.flip() # Update

    clock.tick(fps)

def pgTick():
    if run:
        mainLoop()
    else:
        app.quit()

def startup():
    global run, clock

    setVars(True)
    windowSetup()
    gatherSysInfo()
    SetWindowDisplayAffinity(hwnd, 0x00000011)
    traySetup()

    clock = pg.time.Clock() # Create clock

    threading.Thread(target=trayThread, daemon=True).start()

    qt_timer = qtCore.QTimer()
    qt_timer.timeout.connect(pgTick)
    qt_timer.start(int(1000 / fps))

    app.exec()

startup()

pg.quit() # Quit