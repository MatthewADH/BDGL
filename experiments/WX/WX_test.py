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

    cells = [
        255 if (j + i) % 2 == 0 else 0
        for j in range(display_length)
    ]
    text = "".join(chr(0x2800 + cell) for cell in cells)

    tc.SetValue(text)
    tc.SetInsertionPoint(1 + i % 2)

    i += 1
timer = wx.Timer(frm)
frm.Bind(wx.EVT_TIMER, update, timer)
timer.Start(100)

frm.Show()
tc.SetFocus()
app.MainLoop()