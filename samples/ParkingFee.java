public class ParkingFee {
    public int calc(int t, int h, boolean sub) {
        int x = 0;
        if (t == 1) {
            x = h * 30;
            if (x > 200) x = 200;
        } else if (t == 2) {
            x = h * 50;
            if (x > 350) x = 350;
        } else if (t == 3) {
            x = h * 15;
            if (x > 90) x = 90;
        }
        if (sub) x = x / 2;
        return x;
    }
}
