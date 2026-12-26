package android.app;
import android.os.Bundle;
import android.view.*;
import android.content.Context;
public class Activity extends Context {
  protected void onCreate(Bundle b){}
  public void setContentView(View v){}
  public Window getWindow(){ return null; }
  public boolean requestWindowFeature(int f){ return true; }
  public void setRequestedOrientation(int o){}
  public void onWindowFocusChanged(boolean b){}
  public void onBackPressed(){}
  public void moveTaskToBack(boolean b){}
  public void onDestroy(){}
  public void runOnUiThread(Runnable r){}
}
