import com.comsol.model.*;
import com.comsol.model.util.*;

import java.nio.file.*;
import java.util.Arrays;

public class ComsolRunner {

    private static final String[][] RESULTS = {
        // Numerical tag, table tag, export tag, filename
        {"pev1", "tbl1",  "tbl1", "voltage"},
        {"gev2", "tbl4",  "tbl2", "discharge"},
        {"av1",  "tbl8",  "tbl3", "graphite_concentration"},
        {"av2",  "tbl9",  "tbl4", "LNMO_concentration"},
        {"min1", "tbl10", "tbl5", "electrolyte_minimum"},
        {"gev1", "tbl2",  "tbl6", "discharge_lastpoint"}
    };

    public static void main(String[] args) throws Exception {
        run();
    }

    public static Model run() throws Exception {

        String template = System.getenv("CEI_TEMPLATE");
        String outputDir = System.getenv("CEI_OUTPUT_DIR");
        String runId = System.getenv("CEI_RUN_ID");

        Path dir = Paths.get(outputDir);
        Path output = dir.resolve(runId + ".mph");

        if (Files.exists(output)) {
            throw new IllegalStateException(
                "Output model already exists."
            );
        }

        Model model = ModelUtil.load("Model", template);

        // Configure numerical parameters
        String[] parameters = {
            "mesh_factor",
            "N_radial",
            "dt_max",
            "dt_out",
            "t_end",
            "rtol_num",
            "T_cell",
            "C_rate",
            "V_cutoff"
        };

        for (String parameter : parameters) {
            String value = System.getenv("CEI_" + parameter);

            if (value != null && !value.isEmpty()) {
                model.param().set(parameter, value);
            }

            System.out.println(
                "PARAM " + parameter + " = "
                + model.param().get(parameter)
            );
        }

        String ceiResistance = System.getenv("CEI_R_CEI");

        if (ceiResistance != null && !ceiResistance.isEmpty()) {

            model.param().set("R_CEI", ceiResistance);

            System.out.println(
                "PARAM R_CEI = " + model.param().get("R_CEI")
            );
        }

        // Redirect all exports before solving
        for (String[] row : RESULTS) {

            Path csv = dir.resolve(
                runId + "_" + row[3] + ".csv"
            );

            if (Files.exists(csv)) {
                throw new IllegalStateException(
                    "Export already exists: " + csv
                );
            }

            model.result().export(row[2])
                .set("table", row[1]);

            model.result().export(row[2])
                .set("filename", csv.toString());

            model.result().export(row[2])
                .set("prec", "full");

            model.result().export(row[2])
                .set("header", "on");

            model.result().table(row[1])
                .set("storetable", "inmodel");
        }

        // Remove inherited solution data
        for (String tag : model.sol().tags()) {
            model.sol(tag).clearSolutionData();
        }

        // Remove inherited table data
        for (String[] row : RESULTS) {
            model.result().table(row[1])
                .clearTableData();
        }

        // Rebuild the finite element mesh
        model.component("comp1")
            .mesh("mesh1").clearMesh();

        model.component("comp1")
            .mesh("mesh1").run();

        int actualElements =
            model.component("comp1")
                .mesh("mesh1").getNumElem("edg");

        int expectedElements = (int) Math.round(
            model.param().evaluate("N_mesh_total")
        );

        System.out.println(
            "MESH_ELEMENTS=" + actualElements
        );

        if (actualElements != expectedElements) {
            throw new IllegalStateException(
                "Unexpected mesh element count."
            );
        }

        // Prepare probes for API-based computation
        for (String tag : model.probe().tags()) {
            model.probe(tag).genResult("sol1");
        }

        // Ensure probe preparation did not retain old data
        for (String[] row : RESULTS) {
            model.result().table(row[1])
                .clearTableData();
        }

        // Solve
        long start = System.nanoTime();

        model.study("std1").run();

        double solveSeconds =
            (System.nanoTime() - start) / 1e9;

        System.out.println(
            "STUDY_SECONDS=" + solveSeconds
        );

        // Evaluate derived values
        for (String[] row : RESULTS) {

            // Probe table is populated during solving
            if (!row[0].equals("pev1")) {

                model.result().table(row[1])
                    .clearTableData();

                model.result().numerical(row[0])
                    .set("table", row[1]);

                model.result().numerical(row[0])
                    .setResult();
            }

            int rows = model.result()
                .table(row[1]).getNRows();

            System.out.println(
                "TABLE " + row[1] + " ROWS=" + rows
            );

            if (rows == 0) {
                throw new IllegalStateException(
                    "Empty result table: " + row[1]
                );
            }

            model.result().export(row[2]).run();
        }

        // Preserve the solved model and results
        model.save(output.toString());

        System.out.println("RUN_COMPLETED=" + runId);

        return model;
    }
}