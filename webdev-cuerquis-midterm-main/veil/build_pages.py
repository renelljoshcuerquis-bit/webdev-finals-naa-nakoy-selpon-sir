# Dev helper: regenerates the static HTML pages from one template. Run: python3 build_pages.py
T='''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Veil: a privacy-first social network prototype."><title>@T · Veil</title>
<link rel="icon" href="@Rassets/img/logo.svg"><link rel="stylesheet" href="@Rsrc/css/style.css"></head>
<body data-page="@P" data-root="@R"><header id="nav"></header>
<main class="@C">
@B
</main><footer id="foot"></footer><script src="@Rsrc/js/main.js"></script></body></html>
'''
def form(fields,btn,extra=""):
    return '<form novalidate>'+''.join(f'<label for="{n}">{l}</label><input id="{n}" name="{n}" type="{t}" required autocomplete="{a}">' for n,l,t,a in fields)+f'<p class="msg" role="alert"></p><button class="btn" type="submit">{btn}</button></form>{extra}'
P={
'index':('Home','','wide','''<h1>Say it freely.<br>Keep it private.</h1><p class="lead">Veil is a social space with no trackers, no ad profiles and no AI quietly reading over your shoulder.</p>
<p><a class="btn" href="pages/signup.html">Create an account</a> <a class="btn sec" href="pages/about.html">How it works</a></p>
<div class="grid"><div class="card"><h2>No collection</h2><p>No ads, trackers or analytics.</p></div><div class="card"><h2>You hold the keys</h2><p>Export or erase all your data in one click.</p></div><div class="card"><h2>Auto-delete</h2><p>Let your posts expire after 7 days.</p></div></div>'''),
'pages/login':('Log in','../','auth','<h1>Welcome back</h1>'+form([('username','Username','text','username'),('password','Password','password','current-password')],'Log in','<p>New here? <a href="signup.html">Sign up</a></p>')),
'pages/signup':('Sign up','../','auth','<h1>Join Veil</h1>'+form([('username','Username','text','username'),('name','Display name','text','name'),('password','Password (8+ characters)','password','new-password'),('confirm','Confirm password','password','new-password')],'Create account','<p>Already a member? <a href="login.html">Log in</a></p>')),
'pages/feed':('Feed','../','','''<h1>Feed</h1><form class="card" novalidate><label for="t" class="sr">New post</label><textarea id="t" maxlength="280" rows="3" placeholder="What's on your mind?"></textarea><div class="row"><span class="cnt">0/280</span><button class="btn" type="submit">Post</button></div></form><div id="list"></div>'''),
'pages/profile':('Profile','../','','''<h1 id="pname"></h1><p class="lead" id="puser"></p><p id="pbio"></p><div class="card stats"><div><b id="pcount">0</b>posts</div><div><b id="pdate"></b>joined</div></div>
<h2>Edit profile</h2><form class="card" novalidate><label for="name">Display name</label><input id="name" name="name" maxlength="30"><label for="bio">Bio (160 max)</label><textarea id="bio" name="bio" rows="3" maxlength="160"></textarea><p class="msg" role="status"></p><button class="btn" type="submit">Save</button></form>'''),
'pages/privacy':('Privacy centre','../','','''<h1>Privacy centre</h1><p class="lead">You are in control of everything Veil stores.</p>
<div class="card"><h2>What is stored</h2><p>Your profile, a salted password hash, your posts and likes, on the Veil server. A login token stays in this browser tab. No cookies or analytics.</p></div>
<div class="card row"><div><b>Auto-delete my posts after 7 days</b><br><small>Applied each time you open the feed.</small></div><input id="auto" type="checkbox" style="width:auto" aria-label="Auto-delete posts"></div>
<div class="card row"><div><b>Download my data</b><br><small>A JSON file of your profile and posts.</small></div><button id="export" class="btn sec">Export</button></div>
<div class="card row"><div><b>Erase my account</b><br><small>Removes your account, posts and likes from the server.</small></div><button id="erase" class="btn bad">Erase</button></div>'''),
'pages/about':('About us','../','','''<h1>About Veil</h1><p class="lead">AI can now read, profile and predict us at scale. Veil is a prototype of a social space that refuses to take part.</p>
<h2>Our principles</h2><div class="grid"><div class="card"><h3>Privacy by default</h3><p>We store only what the app needs to work.</p></div><div class="card"><h3>Free expression</h3><p>Write without being scored, ranked or profiled.</p></div><div class="card"><h3>Your data, your call</h3><p>Export or erase it whenever you like.</p></div></div>
<h2>Honest limitations</h2><p>This is a school prototype. Posts are not end-to-end encrypted, and a production version would need HTTPS and a security audit.</p>'''),
}
for k,(t,r,c,b) in P.items():
    pg=k.split('/')[-1]
    out=T.replace('@T',t).replace('@R',r).replace('@P',pg).replace('@C',c).replace('@B',b)
    open(k+'.html','w').write(out)
