import wx

app = wx.App()
frm = wx.Frame(None, title="BDGL Experiment")
pnl = wx.Panel(frm)

tc = wx.TextCtrl(
    pnl,
    value="Hello World",
    style=wx.TE_READONLY
)

display_length = 18
i = 0

def update(event):
    global i

    cells = [1] * display_length
    cells[i % display_length] = 255

    text = "".join(chr(0x2800 + cell) for cell in cells)

    # Append two helper cells.
    text += "\u2800\u2800"

    tc.SetValue(text)
    tc.SetInsertionPoint(display_length + i % 2)

    i += 1

timer = wx.Timer(frm)
frm.Bind(wx.EVT_TIMER, update, timer)
timer.Start(100)

frm.Show()
tc.SetFocus()
app.MainLoop()