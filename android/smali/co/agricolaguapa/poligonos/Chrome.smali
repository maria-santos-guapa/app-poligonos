.class public Lco/agricolaguapa/poligonos/Chrome;
.super Landroid/webkit/WebChromeClient;


# instance fields
.field private final a:Lco/agricolaguapa/poligonos/MainActivity;


# direct methods
.method public constructor <init>(Lco/agricolaguapa/poligonos/MainActivity;)V
    .locals 0

    invoke-direct {p0}, Landroid/webkit/WebChromeClient;-><init>()V

    iput-object p1, p0, Lco/agricolaguapa/poligonos/Chrome;->a:Lco/agricolaguapa/poligonos/MainActivity;

    return-void
.end method


# virtual methods
.method public onGeolocationPermissionsShowPrompt(Ljava/lang/String;Landroid/webkit/GeolocationPermissions$Callback;)V
    .locals 5

    iget-object v0, p0, Lco/agricolaguapa/poligonos/Chrome;->a:Lco/agricolaguapa/poligonos/MainActivity;

    const-string v1, "android.permission.ACCESS_FINE_LOCATION"

    invoke-virtual {v0, v1}, Lco/agricolaguapa/poligonos/MainActivity;->checkSelfPermission(Ljava/lang/String;)I

    move-result v2

    if-nez v2, :cond_0

    const/4 v3, 0x1

    const/4 v4, 0x0

    invoke-interface {p2, p1, v3, v4}, Landroid/webkit/GeolocationPermissions$Callback;->invoke(Ljava/lang/String;ZZ)V

    return-void

    :cond_0
    iput-object p2, v0, Lco/agricolaguapa/poligonos/MainActivity;->geoCb:Landroid/webkit/GeolocationPermissions$Callback;

    iput-object p1, v0, Lco/agricolaguapa/poligonos/MainActivity;->geoOrigin:Ljava/lang/String;

    const/4 v2, 0x2

    new-array v3, v2, [Ljava/lang/String;

    const/4 v4, 0x0

    aput-object v1, v3, v4

    const-string v1, "android.permission.ACCESS_COARSE_LOCATION"

    const/4 v4, 0x1

    aput-object v1, v3, v4

    invoke-virtual {v0, v3, v4}, Lco/agricolaguapa/poligonos/MainActivity;->requestPermissions([Ljava/lang/String;I)V

    return-void
.end method

.method public onShowFileChooser(Landroid/webkit/WebView;Landroid/webkit/ValueCallback;Landroid/webkit/WebChromeClient$FileChooserParams;)Z
    .locals 4

    iget-object v0, p0, Lco/agricolaguapa/poligonos/Chrome;->a:Lco/agricolaguapa/poligonos/MainActivity;

    iget-object v1, v0, Lco/agricolaguapa/poligonos/MainActivity;->fileCb:Landroid/webkit/ValueCallback;

    if-eqz v1, :cond_0

    const/4 v2, 0x0

    invoke-interface {v1, v2}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    :cond_0
    iput-object p2, v0, Lco/agricolaguapa/poligonos/MainActivity;->fileCb:Landroid/webkit/ValueCallback;

    new-instance v1, Landroid/content/Intent;

    const-string v2, "android.intent.action.GET_CONTENT"

    invoke-direct {v1, v2}, Landroid/content/Intent;-><init>(Ljava/lang/String;)V

    const-string v2, "android.intent.category.OPENABLE"

    invoke-virtual {v1, v2}, Landroid/content/Intent;->addCategory(Ljava/lang/String;)Landroid/content/Intent;

    const-string v2, "*/*"

    invoke-virtual {v1, v2}, Landroid/content/Intent;->setType(Ljava/lang/String;)Landroid/content/Intent;

    const/4 v3, 0x2

    :try_start_0
    invoke-virtual {v0, v1, v3}, Lco/agricolaguapa/poligonos/MainActivity;->startActivityForResult(Landroid/content/Intent;I)V
    :try_end_0
    .catch Landroid/content/ActivityNotFoundException; {:try_start_0 .. :try_end_0} :catch_0

    const/4 v3, 0x1

    return v3

    :catch_0
    const/4 v2, 0x0

    invoke-interface {p2, v2}, Landroid/webkit/ValueCallback;->onReceiveValue(Ljava/lang/Object;)V

    iput-object v2, v0, Lco/agricolaguapa/poligonos/MainActivity;->fileCb:Landroid/webkit/ValueCallback;

    const/4 v3, 0x1

    return v3
.end method
