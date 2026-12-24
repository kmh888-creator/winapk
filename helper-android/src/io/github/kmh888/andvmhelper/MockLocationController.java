package io.github.kmh888.andvmhelper;

import android.annotation.SuppressLint;
import android.content.Context;
import android.location.Criteria;
import android.location.Location;
import android.location.LocationManager;
import android.os.Build;
import android.os.SystemClock;

public final class MockLocationController {
    private MockLocationController() {}

    @SuppressLint("MissingPermission")
    public static void apply(Context context, double lat, double lng) {
        LocationManager lm = (LocationManager) context.getSystemService(Context.LOCATION_SERVICE);
        if (lm == null) throw new IllegalStateException("LocationManager unavailable");
        applyProvider(lm, LocationManager.GPS_PROVIDER, lat, lng);
        try { applyProvider(lm, LocationManager.NETWORK_PROVIDER, lat, lng); }
        catch (SecurityException | IllegalArgumentException ignored) {}
    }

    @SuppressLint("MissingPermission")
    private static void applyProvider(LocationManager lm, String provider, double lat, double lng) {
        try { lm.removeTestProvider(provider); } catch (Exception ignored) {}
        lm.addTestProvider(provider, false, false, false, false, true, true, true,
                Criteria.POWER_HIGH, Criteria.ACCURACY_FINE);
        lm.setTestProviderEnabled(provider, true);
        Location l = new Location(provider);
        l.setLatitude(lat);
        l.setLongitude(lng);
        l.setAccuracy(3.0f);
        l.setAltitude(0.0);
        l.setTime(System.currentTimeMillis());
        l.setElapsedRealtimeNanos(SystemClock.elapsedRealtimeNanos());
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            l.setVerticalAccuracyMeters(3.0f);
            l.setBearingAccuracyDegrees(1.0f);
            l.setSpeedAccuracyMetersPerSecond(0.1f);
        }
        lm.setTestProviderLocation(provider, l);
    }

    public static void stop(Context context) {
        LocationManager lm = (LocationManager) context.getSystemService(Context.LOCATION_SERVICE);
        if (lm == null) return;
        for (String p : new String[]{LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER}) {
            try { lm.setTestProviderEnabled(p, false); } catch (Exception ignored) {}
            try { lm.removeTestProvider(p); } catch (Exception ignored) {}
        }
    }
}
