import java.util.List;

public class ReportPrinter {
    public String sales(List<Integer> values) {
        String r = "SALES\n";
        r += "----------\n";
        int sum = 0;
        for (int v : values) {
            sum += v;
            r += v + "\n";
        }
        r += "total: " + sum + "\n";
        return r;
    }

    public String returns(List<Integer> values) {
        String r = "RETURNS\n";
        r += "----------\n";
        int sum = 0;
        for (int v : values) {
            sum += v;
            r += v + "\n";
        }
        r += "total: " + sum + "\n";
        return r;
    }
}
