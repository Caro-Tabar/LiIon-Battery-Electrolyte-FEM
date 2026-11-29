import com.comsol.model.*;
import com.comsol.model.util.*;
import java.nio.file.*;

public class SurfacePostprocessor {

    public static void main(String[] args) throws Exception {
        run();
    }

    public static Model run() throws Exception {

        String input = System.getenv("CEI_INPUT_MODEL");
        String output = System.getenv("CEI_OUTPUT_DIR");

        Model model = ModelUtil.load("Model", input);

        // Reuse the full-cell solution dataset
        // from the existing graphite evaluation.
        String dataset = model.result()
            .numerical("av1").getString("data");

        String[] electrodes = {"graphite", "LNMO"};
        int[] domains = {1, 3};

        String[] types = {
            "MinLine", "MaxLine", "AvLine"
        };

        String[] metrics = {
            "min", "max", "average"
        };

        for (int i = 0; i < electrodes.length; i++) {

            for (int j = 0; j < types.length; j++) {

                String suffix =
                    electrodes[i] + "_surface_" + metrics[j];

                String dv = "surfDV" + i + j;
                String tbl = "surfTBL" + i + j;
                String exp = "surfEXP" + i + j;

                Path file = Paths.get(output)
                    .resolve(suffix + ".csv");

                if (Files.exists(file)) {
                    throw new IllegalStateException(
                        "Output already exists: " + file
                    );
                }

                // Create numerical evaluation
                model.result().numerical()
                    .create(dv, types[j]);

                NumericalFeature feature =
                    model.result().numerical(dv);

                feature.label("DV_" + suffix);

                feature.set("data", dataset);

                feature.selection()
                    .set(new int[]{domains[i]});

                feature.set("expr",
                    new String[]{"liion.cs_surface"});

                feature.set("unit",
                    new String[]{"mol/m^3"});

                feature.set("innerinput", "all");

                // Create dedicated table
                model.result().table()
                    .create(tbl, "Table");

                model.result().table(tbl)
                    .label("TBL_" + suffix);

                feature.set("table", tbl);
                feature.setResult();

                int rows = model.result()
                    .table(tbl).getNRows();

                if (rows == 0) {
                    throw new IllegalStateException(
                        "Empty result: " + suffix
                    );
                }

                // Export numerical results
                model.result().export()
                    .create(exp, "Table");

                model.result().export(exp)
                    .set("table", tbl);

                model.result().export(exp)
                    .set("filename", file.toString());

                model.result().export(exp)
                    .set("prec", "full");

                model.result().export(exp)
                    .set("header", "on");

                model.result().export(exp).run();

                System.out.println(
                    suffix + " ROWS=" + rows
                );
            }
        }

        System.out.println("POSTPROCESS_COMPLETED");

        return model;
    }
}