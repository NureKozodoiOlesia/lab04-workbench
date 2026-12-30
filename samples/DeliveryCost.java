public class DeliveryCost {
    public double cost(String zone, double weight, int days, boolean member) {
        double c = 0;
        if (zone.equals("city")) {
            c = 60 + weight * 8;
        } else if (zone.equals("region")) {
            c = 90 + weight * 12;
        } else {
            c = 150 + weight * 20;
        }
        if (days < 2) {
            c = c * 1.5;
        }
        if (member) {
            c = c - c * 0.07;
        }
        if (c > 1000) {
            c = 1000;
        }
        System.out.println("zone: " + zone);
        System.out.println("weight: " + weight);
        System.out.println("cost: " + c);
        return c;
    }
}
