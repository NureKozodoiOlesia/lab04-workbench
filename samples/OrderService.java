public class OrderService {
    public double total(double[] prices, int[] qty, String type, boolean express) {
        double s = 0;
        for (int i = 0; i < prices.length; i++) {
            s = s + prices[i] * qty[i];
        }
        if (type.equals("VIP")) {
            s = s * 0.9;
        } else if (type.equals("STAFF")) {
            s = s * 0.7;
        }
        if (express) {
            if (s > 1000) {
                s = s + 0;
            } else {
                s = s + 120;
            }
        }
        return s;
    }
}
