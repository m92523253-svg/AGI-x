package com.xat.mobile

import android.app.*
import android.content.*
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.*
import android.view.inputmethod.EditorInfo
import android.view.inputmethod.InputMethodManager
import android.webkit.*
import android.widget.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayInputStream
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.TimeUnit
import java.util.concurrent.atomic.AtomicInteger

class BrowserActivity : Activity() {
    private data class Entry(val title:String,val url:String,val time:Long)
    private data class Tab(var title:String,var url:String,val view:WebView)
    private data class Result(val source:String,val title:String,val url:String,val detail:String)
    private val prefs by lazy { getSharedPreferences("xat_browser",0) }
    private val tabs= mutableListOf<Tab>()
    private var active=0
    private var desktop=false
    private var blocker=true
    private lateinit var address:EditText
    private lateinit var host:FrameLayout
    private lateinit var strip:LinearLayout
    private lateinit var progress:ProgressBar
    private var picker:ValueCallback<Array<Uri>>?=null
    private var downloadButton:Button?=null
    private val blockedCount=AtomicInteger(0)

    override fun onCreate(savedInstanceState:Bundle?) {
        super.onCreate(savedInstanceState)
        desktop=prefs.getBoolean("desktop_mode",false); blocker=prefs.getBoolean("ad_block",true)
        val root=LinearLayout(this).apply { orientation=1; setBackgroundColor(0xFF101318.toInt()) }
        val bar=LinearLayout(this).apply { gravity=Gravity.CENTER_VERTICAL; setPadding(5,5,5,4) }
        bar.addView(btn("‹"){ current()?.view?.let{if(it.canGoBack())it.goBack()} },LinearLayout.LayoutParams(36,44))
        bar.addView(btn("›"){ current()?.view?.let{if(it.canGoForward())it.goForward()} },LinearLayout.LayoutParams(36,44))
        address=EditText(this).apply {
            isSingleLine=true; hint="Search XAT or enter address"; setTextColor(Color.WHITE); setHintTextColor(0xFF9AA4B2.toInt())
            setBackgroundColor(0xFF252B34.toInt()); setPadding(10,4,10,4); imeOptions=EditorInfo.IME_ACTION_GO
            setOnEditorActionListener{_,a,_->if(a==EditorInfo.IME_ACTION_GO||a==EditorInfo.IME_ACTION_DONE){navigate(text.toString());true}else false}
        }
        bar.addView(address,LinearLayout.LayoutParams(0,44,1f))
        bar.addView(btn("↻"){current()?.view?.reload()},LinearLayout.LayoutParams(36,44))
        bar.addView(btn("+"){newTab()},LinearLayout.LayoutParams(36,44))
        root.addView(bar)
        progress=ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal).apply{max=100}
        root.addView(progress,LinearLayout.LayoutParams(-1,3))
        strip=LinearLayout(this).apply{setPadding(3,2,3,2)}
        root.addView(strip,LinearLayout.LayoutParams(-1,36))
        host=FrameLayout(this); root.addView(host,LinearLayout.LayoutParams(-1,0,1f))
        val bottom=LinearLayout(this).apply{gravity=Gravity.CENTER}
        listOf("Home","Find","★","Tabs","Menu").forEach { label ->
            bottom.addView(btn(label){when(label){"Home"->home(); "Find"->findPage(); "★"->bookmark(); "Tabs"->showTabs(); else->menu()}},LinearLayout.LayoutParams(0,43,1f))
        }
        root.addView(bottom); setContentView(root)
        newTab()
    }

    private fun btn(s:String,action:()->Unit)=Button(this).apply{text=s;isAllCaps=false;textSize=12f;setPadding(2,0,2,0);setOnClickListener{action()}}
    private fun current()=tabs.getOrNull(active)
    private fun newTab(url:String?=null) {
        if(tabs.size>=12){toast("Maximum 12 tabs");return}
        val w=WebView(this)
        w.settings.apply{
            javaScriptEnabled=true;domStorageEnabled=true;loadsImagesAutomatically=true
            javaScriptCanOpenWindowsAutomatically=false;setSupportMultipleWindows(false)
            builtInZoomControls=true;displayZoomControls=false;useWideViewPort=true;loadWithOverviewMode=true
            safeBrowsingEnabled=true;userAgentString=if(desktop)DESKTOP_UA else WebSettings.getDefaultUserAgent(this@BrowserActivity)
        }
        w.addJavascriptInterface(Bridge(w),"XAT")
        w.webViewClient=object:WebViewClient(){
            override fun shouldInterceptRequest(view:WebView,req:WebResourceRequest):WebResourceResponse?{
                val requestHost=req.url.host?: ""
                val pageHost=runCatching{Uri.parse(view.url).host.orEmpty()}.getOrDefault("")
                val allowlisted=prefs.getStringSet("ad_block_allowlist", emptySet())?.contains(pageHost)==true
                if(blocker&&!allowlisted&&blocked(requestHost)){blockedCount.incrementAndGet();return WebResourceResponse("text/plain","utf-8",ByteArrayInputStream(ByteArray(0)))}
                return super.shouldInterceptRequest(view,req)
            }
            override fun shouldOverrideUrlLoading(view:WebView,req:WebResourceRequest):Boolean{
                val u=req.url
                return when(u.scheme?.lowercase(Locale.ROOT)){"http","https"->false;"mailto","tel","sms"->{runCatching{startActivity(Intent(Intent.ACTION_VIEW,u))};true};else->true}
            }
            override fun onPageStarted(view:WebView,url:String,favicon:android.graphics.Bitmap?){if(current()?.view===view){address.setText(url);progress.visibility=View.VISIBLE}}
            override fun onPageFinished(view:WebView,url:String){
                val t=tabs.firstOrNull{it.view===view}?:return
                t.url=url;t.title=view.title?.takeIf{it.isNotBlank()}?:if(url.startsWith("https://xat.local/"))"XAT Search" else url;address.setText(if(url.startsWith("data:"))"XAT Search" else url);progress.visibility=View.GONE
                if(!url.startsWith("data:")&&!url.startsWith("xat:")){prefs.edit().putString("last_url",url).apply();history(view.title?:url,url)}
                refreshTabs()
            }
        }
        w.webChromeClient=object:WebChromeClient(){
            override fun onProgressChanged(view:WebView,p:Int){progress.progress=p}
            override fun onShowFileChooser(view:WebView,cb:ValueCallback<Array<Uri>>,params:FileChooserParams):Boolean{
                picker?.onReceiveValue(null);picker=cb
                return try{startActivityForResult(params.createIntent(),7301);true}catch(e:Exception){picker=null;false}
            }
        }
        w.setDownloadListener{u,ua,cd,mime,_->download(u,ua,cd,mime)}
        current()?.view?.visibility=View.GONE
        tabs.add(Tab("XAT",url?:HOME,w));active=tabs.lastIndex
        host.addView(w,FrameLayout.LayoutParams(-1,-1))
        addDownloadFloat()
        if(url==null||url==HOME)home() else w.loadUrl(url)
        refreshTabs()
    }
    private fun addDownloadFloat(){
        if(downloadButton!=null){downloadButton?.bringToFront();return}
        val b=Button(this).apply{text="↓";textSize=22f;isAllCaps=false;setTextColor(Color.WHITE);setBackgroundColor(0xFF6750A4.toInt());elevation=10f;contentDescription="Download current page";setOnClickListener{confirmDownload()}}
        val lp=FrameLayout.LayoutParams(58,58,Gravity.BOTTOM or Gravity.END).apply{setMargins(0,0,18,20)}
        b.setOnTouchListener(object:View.OnTouchListener{
            var x=0f;var y=0f;var right=0;var bottom=0;var moved=false
            override fun onTouch(v:View,e:MotionEvent):Boolean{
                val p=v.layoutParams as FrameLayout.LayoutParams
                when(e.action){
                    MotionEvent.ACTION_DOWN->{x=e.rawX;y=e.rawY;right=p.rightMargin;bottom=p.bottomMargin;moved=false;return false}
                    MotionEvent.ACTION_MOVE->{val dx=e.rawX-x;val dy=e.rawY-y;if(kotlin.math.abs(dx)+kotlin.math.abs(dy)>12)moved=true
                        if(moved){p.rightMargin=(right-dx).toInt().coerceAtLeast(0);p.bottomMargin=(bottom-dy).toInt().coerceAtLeast(0);v.layoutParams=p;return true}}
                    MotionEvent.ACTION_UP->if(moved)return true
                };return false
            }
        })
        host.addView(b,lp)
        downloadButton=b
        b.bringToFront()
    }
    private fun refreshTabs(){
        strip.removeAllViews()
        tabs.forEachIndexed{i,t->val tabButton=btn((if(i==active)"● " else "")+t.title.take(10)){switch(i)};tabButton.setOnLongClickListener{close(i);true};strip.addView(tabButton,LinearLayout.LayoutParams(0,32,1f))}
    }
    private fun switch(i:Int){if(i !in tabs.indices)return;current()?.view?.visibility=View.GONE;active=i;current()?.view?.visibility=View.VISIBLE;address.setText(current()?.url);refreshTabs()}
    private fun close(i:Int){if(i !in tabs.indices)return;val t=tabs.removeAt(i);host.removeView(t.view);t.view.destroy();if(tabs.isEmpty())newTab()else switch(i.coerceAtMost(tabs.lastIndex))}
    private fun navigate(raw:String){
        val s=raw.trim();if(s.isEmpty())return
        if(s=="xat://"||s.equals("home",true)){home();return}
        if(s.matches(Regex("(?i)^https?://.*"))||s.matches(Regex("(?i)^[a-z0-9.-]+\\.[a-z]{2,}(:[0-9]+)?(/.*)?$"))){
            val u=if(s.startsWith("http",true))s else "https://"+s
            (getSystemService(INPUT_METHOD_SERVICE) as InputMethodManager).hideSoftInputFromWindow(address.windowToken,0);current()?.view?.loadUrl(u)
        }else discover(s)
    }
    private fun home(){
        val html="""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>XAT</title><style>
        *{box-sizing:border-box}body{margin:0;background:#101318;color:#f5f5f7;font:16px system-ui}main{max-width:760px;margin:0 auto;padding:12vh 22px}
        h1{text-align:center;font-size:54px;letter-spacing:-3px;color:#c7b7ff;margin:0}.tag{text-align:center;color:#aab2c0;margin:6px 0 34px}
        form{display:flex;gap:8px;background:#222833;border:1px solid #414a59;border-radius:18px;padding:8px}input{flex:1;min-width:0;background:transparent;border:0;outline:0;color:white;font-size:16px;padding:10px}
        button{border:0;border-radius:12px;background:#8064d8;color:white;font-weight:700;padding:0 18px;min-height:44px}.chips{text-align:center;color:#d4d8e0;margin:25px 0;font-size:13px;line-height:2}
        .note{text-align:center;color:#8f99a8;font-size:12px;line-height:1.6}</style></head><body><main><h1>XAT</h1><div class="tag">Explore beyond one search engine.</div>
        <form onsubmit="event.preventDefault();XAT.search(document.getElementById('q').value)"><input id="q" placeholder="Search research, archives, code and knowledge"><button>Discover</button></form>
        <div class="chips">Academic research　·　Web archives　·　Open source　·　Encyclopedic</div>
        <div class="note">Independent public indexes searched in parallel.<br>Every result identifies its source and links to the original page.</div></main></body></html>"""
        current()?.view?.loadDataWithBaseURL("https://xat.local/",html,"text/html","UTF-8",null);address.setText("XAT Search")
    }
    private inner class Bridge(private val owner:WebView){
        @JavascriptInterface fun search(q:String){
            if(owner.url?.startsWith("https://xat.local/") == true) runOnUiThread { if(current()?.view===owner) discover(q) }
        }
    }
    private fun discover(query:String){
        val q=query.trim();if(q.isEmpty())return
        val w=current()?.view?:return;address.setText(q);progress.visibility=View.VISIBLE;progress.isIndeterminate=true
        Thread{
            val enc=URLEncoder.encode(q,"UTF-8")
            val jobs=listOf(
                "OpenAlex" to {openAlex(enc)},"Crossref" to {crossref(enc)},"Internet Archive" to {archive(enc)},
                "GitHub" to {github(enc)},"Wikipedia" to {wiki(enc)}
            )
            val pool=Executors.newFixedThreadPool(jobs.size)
            val fs=jobs.map{job -> job.first to pool.submit<List<Result>>{job.second.invoke()}}
            val found= mutableListOf<Result>();val failed= mutableListOf<String>()
            fs.forEach{(name,f)->try{found.addAll(f.get(13,TimeUnit.SECONDS))}catch(e:Exception){failed.add(name)}}
            pool.shutdownNow()
            val unique=found.distinctBy{it.url.trimEnd('/').lowercase(Locale.ROOT)}.take(35)
            val html=resultsHtml(q,unique,failed)
            runOnUiThread{if(current()?.view===w){progress.isIndeterminate=false;progress.visibility=View.GONE;w.loadDataWithBaseURL("https://xat.local/",html,"text/html","UTF-8",null);refreshTabs()}}
        }.start()
    }
    private fun json(url:String):JSONObject{
        val c=URL(url).openConnection() as HttpURLConnection;c.connectTimeout=8000;c.readTimeout=9000
        c.setRequestProperty("User-Agent","XATBrowser/0.5 Android public discovery");c.setRequestProperty("Accept","application/json")
        try{return JSONObject(c.inputStream.bufferedReader(Charsets.UTF_8).use{it.readText()})}finally{c.disconnect()}
    }
    private fun jsonArray(url:String):JSONArray{
        val c=URL(url).openConnection() as HttpURLConnection;c.connectTimeout=8000;c.readTimeout=9000
        c.setRequestProperty("User-Agent","XATBrowser/0.5 Android public discovery");c.setRequestProperty("Accept","application/json")
        try{return JSONArray(c.inputStream.bufferedReader(Charsets.UTF_8).use{it.readText()})}finally{c.disconnect()}
    }
    private fun openAlex(q:String):List<Result>{
        val a=json("https://api.openalex.org/works?search=$q&per-page=6").optJSONArray("results")?:JSONArray()
        return (0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val title=o.optString("title")
            val url=o.optString("doi").takeIf{it.startsWith("https://")}?:o.optJSONObject("primary_location")?.optString("landing_page_url")?:o.optString("id")
            if(title.isBlank()||url.isBlank())null else Result("OpenAlex · scholarly works",title,url,"Academic work")}
    }
    private fun crossref(q:String):List<Result>{
        val a=json("https://api.crossref.org/works?query=$q&rows=6").optJSONObject("message")?.optJSONArray("items")?:JSONArray()
        return (0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val title=o.optJSONArray("title")?.optString(0)?:"";val u=o.optString("URL")
            if(title.isBlank()||!u.startsWith("http"))null else Result("Crossref · scholarly metadata",title,u,o.optString("publisher","Research publication"))}
    }
    private fun archive(q:String):List<Result>{
        val a=json("https://archive.org/advancedsearch.php?q=$q&fl[]=identifier,title,description&rows=6&page=1&output=json").optJSONObject("response")?.optJSONArray("docs")?:JSONArray()
        return (0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val id=o.optString("identifier");val t=o.optString("title")
            if(id.isBlank()||t.isBlank())null else Result("Internet Archive · archive catalog",t,"https://archive.org/details/$id",o.optString("description").take(150))}
    }
    private fun github(q:String):List<Result>{
        val a=json("https://api.github.com/search/repositories?q=$q&sort=stars&per_page=6").optJSONArray("items")?:JSONArray()
        return (0 until a.length()).mapNotNull{i->val o=a.optJSONObject(i)?:return@mapNotNull null;val t=o.optString("full_name");val u=o.optString("html_url")
            if(t.isBlank()||!u.startsWith("https://github.com/"))null else Result("GitHub · public repositories",t,u,o.optString("description").take(180))}
    }
    private fun wiki(q:String):List<Result>{
        val a=jsonArray("https://en.wikipedia.org/w/api.php?action=opensearch&search=$q&limit=6&namespace=0&format=json")
        val ts=a.optJSONArray(1)?:JSONArray();val ds=a.optJSONArray(2)?:JSONArray();val us=a.optJSONArray(3)?:JSONArray()
        return (0 until ts.length()).mapNotNull{i->val t=ts.optString(i);val u=us.optString(i);if(t.isBlank()||!u.startsWith("https://"))null else Result("Wikipedia · encyclopedia",t,u,ds.optString(i))}
    }
    private fun resultsHtml(q:String,rs:List<Result>,failed:List<String>):String{
        fun e(s:String)=s.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\"","&quot;").replace("'","&#39;")
        val cards=rs.joinToString(""){r->"<article><small>"+e(r.source)+"</small><a href=\""+e(r.url)+"\">"+e(r.title)+"</a><p>"+e(r.detail)+"</p><div class=\"url\">"+e(r.url)+"</div></article>"}
            .ifEmpty{"<p>No results returned. Try a broader query or search again.</p>"}
        val status=if(failed.isEmpty())"All queried providers responded." else "Unavailable: "+failed.joinToString(", ")+"."
        return """<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>XAT Discovery</title><style>
        *{box-sizing:border-box}body{margin:0;background:#101318;color:#f2f4f8;font:15px system-ui}header,main{max-width:850px;margin:auto;padding:16px}
        .brand{color:#c7b7ff;font-size:26px;font-weight:850}.status,.foot{font-size:12px;color:#9da7b5;line-height:1.5}
        article{padding:16px 2px;border-bottom:1px solid #303743}small{display:block;color:#b9a8ff;font-size:12px;margin-bottom:7px}
        a{color:#a9c8ff;font-size:17px;font-weight:650;text-decoration:none}p{color:#c2c9d4;line-height:1.45;margin:7px 0}.url{font-size:11px;color:#8793a3;overflow-wrap:anywhere}
        </style></head><body><header><div class="brand">XAT Discovery</div><div>Results for: """+e(q)+"""</div><div class="status">"""+e(status)+" "+rs.size+""" results · public indexes only</div></header>
        <main>"""+cards+"""<div class="foot">Sources are identified on each result. Open the original page to verify details. Index coverage and ranking vary; missing results do not prove content does not exist.</div></main></body></html>"""
    }
    private fun blocked(input:String):Boolean{val h=input.lowercase(Locale.ROOT).trimEnd('.');return BLOCKED.any{h==it||h.endsWith("."+it)}}
    private fun confirmDownload(){
        val u=current()?.view?.url?:return
        if((!u.startsWith("http://")&&!u.startsWith("https://"))||u.startsWith("https://xat.local/")){toast("Open a public web resource first");return}
        AlertDialog.Builder(this).setTitle("Download current URL?")
            .setMessage("Uses Android Download Manager for ordinary HTTP(S) resources. DRM streams, protected media and access-controlled content are not supported.")
            .setNegativeButton("Cancel",null).setPositiveButton("Download"){_,_->download(u,current()?.view?.settings?.userAgentString?:"","", "application/octet-stream")}.show()
    }
    private fun download(u:String,ua:String,cd:String,mime:String){
        if(!u.startsWith("http://")&&!u.startsWith("https://")){toast("Only HTTP(S) downloads are supported");return}
        runCatching{
            val name=URLUtil.guessFileName(u,cd,mime)
            val req=DownloadManager.Request(Uri.parse(u)).setTitle(name).setDescription("Downloading with XAT")
                .setMimeType(mime).addRequestHeader("User-Agent",ua.ifBlank{WebSettings.getDefaultUserAgent(this)})
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS,name)
            CookieManager.getInstance().getCookie(u)?.let{req.addRequestHeader("Cookie",it)}
            (getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(req);toast("Download started: "+name)
        }.onFailure{toast("Download failed: "+it.message)}
    }
    private fun history(title:String,url:String){val a=entries("history");a.removeAll{it.url==url};a.add(0,Entry(title,url,System.currentTimeMillis()));save("history",a.take(500))}
    private fun entries(key:String):MutableList<Entry>{
        val a=runCatching{JSONArray(prefs.getString(key,"[]"))}.getOrElse{JSONArray()};val out=mutableListOf<Entry>()
        for(i in 0 until a.length())runCatching{val o=a.getJSONObject(i);out.add(Entry(o.optString("title"),o.optString("url"),o.optLong("time")))}
        return out
    }
    private fun save(key:String,items:List<Entry>){val a=JSONArray();items.forEach{a.put(JSONObject().put("title",it.title).put("url",it.url).put("time",it.time))};prefs.edit().putString(key,a.toString()).apply()}
    private fun bookmark(){val t=current()?:return;val a=entries("bookmarks");if(a.removeAll{it.url==t.url})toast("Bookmark removed")else{a.add(0,Entry(t.title,t.url,System.currentTimeMillis()));toast("Bookmarked")};save("bookmarks",a)}
    private fun menu(){
        val pageHost=runCatching{Uri.parse(current()?.view?.url?:"").host.orEmpty()}.getOrDefault("")
        val allowlisted=prefs.getStringSet("ad_block_allowlist", emptySet())?.contains(pageHost)==true
        val items=arrayOf("History","Bookmarks","Downloads","Clear history","Desktop site: "+if(desktop)"On"else"Off","Ad/tracker blocker: "+if(blocker)"On"else"Off","Clear cache and cookies","Open page externally","Block stats: "+blockedCount.get(),"Allowlist this site: "+if(allowlisted)"On"else"Off","Offline audio library")
        AlertDialog.Builder(this).setTitle("XAT Browser").setItems(items){_,i->when(i){
            0->showEntries("history");1->showEntries("bookmarks");2->downloads()
            3->AlertDialog.Builder(this).setMessage("Clear browsing history?").setNegativeButton("Cancel",null).setPositiveButton("Clear"){_,_->save("history",emptyList());toast("History cleared")}.show()
            4->{desktop=!desktop;prefs.edit().putBoolean("desktop_mode",desktop).apply();tabs.forEach{it.view.settings.userAgentString=if(desktop)DESKTOP_UA else WebSettings.getDefaultUserAgent(this);it.view.reload()}}
            5->{blocker=!blocker;prefs.edit().putBoolean("ad_block",blocker).apply();toast("Ad/tracker blocking "+if(blocker)"enabled"else"disabled");current()?.view?.reload()}
            6->{tabs.forEach{it.view.clearCache(true)};CookieManager.getInstance().removeAllCookies(null);CookieManager.getInstance().flush();toast("Cache and cookies cleared")}
            7->current()?.view?.url?.let{startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(it)))}
            8->AlertDialog.Builder(this).setTitle("XAT blocker statistics").setMessage("Blocked third-party requests this session: ${blockedCount.get()}\\nThe count resets when you reset it or close XAT.").setNeutralButton("Reset"){_,_->blockedCount.set(0)}.setPositiveButton("Close",null).show()
            9->{if(pageHost.isBlank()||pageHost=="xat.local"){toast("Open a website first")}else{val sites=prefs.getStringSet("ad_block_allowlist",emptySet())?.toMutableSet()?:mutableSetOf();if(!sites.add(pageHost))sites.remove(pageHost);prefs.edit().putStringSet("ad_block_allowlist",sites).apply();toast(if(sites.contains(pageHost))"Filtering paused for $pageHost"else"Filtering restored for $pageHost");current()?.view?.reload()}}
            10->showOfflineAudio()
        }}.show()
    }
    private fun showEntries(key:String){val a=entries(key);if(a.isEmpty()){toast("No entries");return}
        AlertDialog.Builder(this).setTitle(if(key=="history")"History"else"Bookmarks").setItems(a.map{it.title+"\n"+it.url}.toTypedArray()){_,i->navigate(a[i].url)}
            .setNeutralButton("Clear"){_,_->save(key,emptyList())}.show()
    }
    private fun downloads(){
        val c=(getSystemService(DOWNLOAD_SERVICE) as DownloadManager).query(DownloadManager.Query());val labels=mutableListOf<String>()
        c.use{while(it.moveToNext())labels.add(it.getString(it.getColumnIndexOrThrow(DownloadManager.COLUMN_TITLE))+" — "+it.getLong(it.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR))+" bytes")}
        AlertDialog.Builder(this).setTitle("Downloads").setItems(labels.toTypedArray(),null).setPositiveButton("Android downloads"){_,_->runCatching{startActivity(Intent(DownloadManager.ACTION_VIEW_DOWNLOADS))}}.setNegativeButton("Close",null).show()
    }
    private fun showOfflineAudio(){
        val manager=getSystemService(DOWNLOAD_SERVICE) as DownloadManager
        val cursor=manager.query(DownloadManager.Query().setFilterByStatus(DownloadManager.STATUS_SUCCESSFUL))
        data class MediaFile(val id:Long,val title:String,val mime:String)
        val files=mutableListOf<MediaFile>()
        cursor.use{c->
            val titleCol=c.getColumnIndex(DownloadManager.COLUMN_TITLE)
            val mimeCol=c.getColumnIndex(DownloadManager.COLUMN_MEDIA_TYPE)
            val idCol=c.getColumnIndex(DownloadManager.COLUMN_ID)
            while(c.moveToNext()){
                val title=c.getString(titleCol)?: "Downloaded media"
                val mime=if(mimeCol>=0)c.getString(mimeCol).orEmpty() else ""
                val lower=title.lowercase(Locale.ROOT)
                val media=mime.startsWith("audio/")||mime.startsWith("video/")||
                    listOf(".mp3",".m4a",".aac",".flac",".ogg",".opus",".wav",".mp4",".m4v",".webm",".mkv").any{lower.endsWith(it)}
                if(media)files.add(MediaFile(c.getLong(idCol),title,mime.ifBlank{"Media file"}))
            }
        }
        if(files.isEmpty()){toast("No completed audio or video downloads yet");return}
        AlertDialog.Builder(this).setTitle("Offline media · original quality")
            .setItems(files.map{"${it.title} — ${it.mime}"}.toTypedArray()){_,index->
                val file=files[index]
                val uri=manager.getUriForDownloadedFile(file.id)
                if(uri==null){toast("This download is no longer available");return@setItems}
                val intent=Intent(this,OfflineMediaService::class.java).apply{
                    action=OfflineMediaService.ACTION_PLAY
                    putExtra(OfflineMediaService.EXTRA_URI,uri.toString())
                    putExtra(OfflineMediaService.EXTRA_TITLE,file.title)
                }
                try{
                    if(android.os.Build.VERSION.SDK_INT>=26)startForegroundService(intent)else startService(intent)
                    toast("Playing ${file.title}")
                }catch(e:Exception){toast("Could not start offline playback: ${e.message}")}
            }.setNegativeButton("Close",null).show()
    }
    private fun showTabs(){AlertDialog.Builder(this).setTitle("Tabs").setItems(tabs.map{it.title}.toTypedArray()){_,i->switch(i)}.setPositiveButton("New tab"){_,_->newTab()}.show()}
    private fun findPage(){val input=EditText(this).apply{hint="Find text on page"};AlertDialog.Builder(this).setTitle("Find in page").setView(input)
        .setPositiveButton("Find"){_,_->current()?.view?.findAllAsync(input.text.toString())}.setNeutralButton("Next"){_,_->current()?.view?.findNext(true)}
        .setNegativeButton("Close"){_,_->current()?.view?.clearMatches()}.show()}
    private fun toast(s:String)=Toast.makeText(this,s,Toast.LENGTH_SHORT).show()
    @Deprecated("WebView file chooser compatibility")
    override fun onActivityResult(r:Int,c:Int,d:Intent?){super.onActivityResult(r,c,d);if(r==7301){val a=if(c==RESULT_OK&&d!=null)WebChromeClient.FileChooserParams.parseResult(c,d)else null;picker?.onReceiveValue(a);picker=null}}
    @Suppress("DEPRECATION") override fun onBackPressed(){val w=current()?.view;if(w?.canGoBack()==true)w.goBack()else if(tabs.size>1)close(active)else super.onBackPressed()}
    override fun onDestroy(){tabs.forEach{it.view.stopLoading();it.view.destroy()};tabs.clear();super.onDestroy()}
    companion object{
        private const val HOME="xat://home"
        private const val DESKTOP_UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        private val BLOCKED=setOf("doubleclick.net","googlesyndication.com","googleadservices.com","adservice.google.com","adnxs.com","adsrvr.org","adform.net","taboola.com","outbrain.com","scorecardresearch.com","criteo.com","criteo.net","quantserve.com","hotjar.com","mixpanel.com","segment.io","googletagmanager.com","google-analytics.com","facebook.net","connect.facebook.net","pixel.facebook.com","branch.io","appsflyer.com")
    }
}