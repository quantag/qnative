#!/bin/bash
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Quantag IT Solutions GmbH
#
# hybrid_vqe as a Slurm job:   sbatch hybrid_vqe.sbatch
#
#SBATCH --job-name=hybrid_vqe
#SBATCH --nodes=1
#SBATCH --ntasks=8
#SBATCH --cpus-per-task=1
#SBATCH --time=00:10:00
#SBATCH --output=hybrid_vqe-%j.out
#
# On a cluster whose Slurm has QRMI's plugin, a job asks for a quantum computer as for any other resource. Take one
# "#" off the next line, name the centre's QPU, and point QARM_CONFIG at a file that says {"backend": "qrmi"}:
##SBATCH --qpu=ibm_fez

# the simulator of each rank uses this many threads
export OMP_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}

# spins, layers, steps, shots (0: exact energies; on a quantum computer 1000 when left out)
srun ./hybrid_vqe ${HYBRID_VQE_ARGS:-16 2 40}
