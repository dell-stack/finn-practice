import sys, re
src = open('/mnt/project-files/finn-practice/index.html', encoding='utf-8').read()
def rep(old, new):
    global src
    assert src.count(old)==1, old[:60]
    src = src.replace(old, new)
# full document head for standalone hosting
rep('<title>Finn\'s Practice</title>\n<meta name="claude:viewport-fit-sides" content="cover">',
'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Finn's Practice">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="theme-color" content="#EAF3FA">
<link rel="apple-touch-icon" href="icon-180.png">
<link rel="manifest" href="manifest.webmanifest">
<title>Finn's Practice</title>''')
# grown-ups copy: only mention AI hints where they exist
rep(' Pip uses Claude for extra hints; it is told the answer so it can avoid saying it, and any reply that slips is replaced by a written hint.',
    ' Every question has two written hints and a solved example of a similar problem, so Pip always has a next step.')
rep('''      h("h2",{},"Make a lesson from a homework photo"),
      h("p",{},"Take a photo of tonight's worksheet. Claude reads it and writes new practice for the same skills. You can also send the photo in your Claude project and a lesson will be made for you."),
      h("div",{class:"tbtns",style:"align-items:center"}, file, subjSel, makeBtn), status),''',
'''      h("h2",{},"New lessons from homework"),
      h("p",{},"Send photos of Finn's homework to the Finn HW help project. New practice for the same skills is added to this app, usually the same evening. Pull down or reopen the app to see it."),
      (photoRow = h("div",{class:"tbtns",style:"align-items:center",hidden:true}, file, subjSel, makeBtn)), status),''')
rep('let status2;', 'let status2, photoRow;')
rep('    weeklyPanel(),\n    sessionPanel(),', '    weeklyPanel(),\n    sessionPanel(),')
src = src.replace('  );\n}\nlet status2, photoRow;', '  );\n  getSample().then(s=>{ if(s && photoRow) photoRow.hidden = false; });\n}\nlet status2, photoRow;')
assert 'photoRow.hidden = false' in src
# offline support + end document
rep('home();\n</script>', '''home();
if("serviceWorker" in navigator && location.protocol==="https:"){ navigator.serviceWorker.register("sw.js").catch(()=>{}); }
</script>''')
src = src.rstrip() + '\n</body>\n</html>\n'
# put body open after </style> head end
i = src.index('</style>') + len('</style>')
src = src[:i] + '\n</head>\n<body>' + src[i:]
open('/mnt/project-files/finn-practice/site/index.html','w',encoding='utf-8').write(src)
print("ok", len(src))
