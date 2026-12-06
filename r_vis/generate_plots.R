#!/usr/bin/env Rscript
# Generate publication-quality Risk of Bias summary and traffic light plots
# Powered by mcguinlu/robvis (https://github.com/mcguinlu/robvis)

suppressPackageStartupMessages({
  library(ggplot2)
  library(tidyr)
  library(scales)
  library(dplyr)
  library(stringr)
  library(magrittr)
  library(purrr)
})

args <- commandArgs(trailingOnly = TRUE)

get_arg <- function(flag, default = NULL) {
  idx <- which(args == flag)
  if (length(idx) == 0 || idx[1] >= length(args)) return(default)
  args[idx[1] + 1]
}

has_flag <- function(flag) {
  flag %in% args
}

csv_path <- get_arg("--csv")
tool <- get_arg("--tool", "ROB2")
outdir <- get_arg("--outdir", ".")
palette <- get_arg("--palette", "cochrane")
weighted <- has_flag("--weighted")
overall <- !has_flag("--no-overall")
psize <- as.numeric(get_arg("--psize", "10"))
dpi <- as.numeric(get_arg("--dpi", "600"))
fmt <- tolower(get_arg("--format", "png"))
robvis_dir <- get_arg("--robvis-dir", NULL)

if (is.null(csv_path) || !file.exists(csv_path)) {
  stop("Usage: Rscript generate_plots.R --csv <path> --tool <ROB2|ROB2-Cluster|ROBINS-I|ROBINS-E|QUADAS-2|QUIPS|Generic> --outdir <dir>")
}

dir.create(outdir, recursive = TRUE, showWarnings = FALSE)

# Load robvis package if installed, otherwise source vendored robvis R files
if (requireNamespace("robvis", quietly = TRUE)) {
  library(robvis)
} else {
  if (is.null(robvis_dir)) {
    # Locate relative to this script
    file_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
    script_dir <- if (length(file_arg) > 0) dirname(sub("^--file=", "", file_arg[1])) else "."
    robvis_dir <- file.path(script_dir, "robvis")
  }
  for (f in c("utils-pipe.R", "helpers.R", "rob_tools.R", "rob_summary.R", "rob_traffic_light.R", "rob_save.R")) {
    fpath <- file.path(robvis_dir, f)
    if (!file.exists(fpath)) stop(paste("Missing vendored robvis file:", fpath))
    source(fpath, local = FALSE)
  }
}

df <- read.csv(csv_path, header = TRUE, stringsAsFactors = FALSE, check.names = FALSE)

# Note: ROB2-Cluster in robvis only supports rob_traffic_light(); for summary plot fall back to Generic
summary_tool <- if (tool == "ROB2-Cluster") "Generic" else tool

# Prepare data for traffic light (drop Weight column if present and tool is not Generic)
tf_df <- df
if ("Weight" %in% colnames(tf_df) && tool != "Generic") {
  tf_df <- tf_df[, setdiff(colnames(tf_df), "Weight"), drop = FALSE]
}

# Prepare data for summary plot (if weighted == FALSE, drop Weight column so robvis checks pass cleanly)
summ_df <- df
if (!weighted && "Weight" %in% colnames(summ_df)) {
  summ_df <- summ_df[, setdiff(colnames(summ_df), "Weight"), drop = FALSE]
}

save_plot_any <- function(plot_obj, out_file, width, height, dpi) {
  if (fmt %in% c("png", "jpeg", "tiff", "eps")) {
    rob_save(plot_obj, file = out_file, width = width, height = height, dpi = dpi)
  } else {
    ggplot2::ggsave(
      out_file,
      plot = plot_obj,
      width = ifelse(width == "default", plot_obj$rec_width, width),
      height = ifelse(height == "default", plot_obj$rec_height, height),
      units = "in",
      dpi = dpi,
      limitsize = FALSE
    )
  }
}

# 1. Traffic light plot
tf_plot <- rob_traffic_light(
  data = tf_df,
  tool = tool,
  colour = palette,
  psize = psize,
  overall = overall
)
tf_out <- file.path(outdir, paste0("rob_traffic_light.", fmt))
save_plot_any(tf_plot, tf_out, "default", "default", dpi)
cat(paste0("Saved traffic light plot: ", tf_out, "\n"))

# 2. Summary bar plot
summ_plot <- rob_summary(
  data = summ_df,
  tool = summary_tool,
  overall = overall,
  weighted = weighted,
  colour = palette
)
summ_out <- file.path(outdir, paste0("rob_summary.", fmt))
save_plot_any(summ_plot, summ_out, "default", "default", dpi)
cat(paste0("Saved summary plot: ", summ_out, "\n"))
