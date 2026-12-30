// The thread in which run-hook.mjs runs a check that it must be able to stop.
import { parentPort, workerData } from 'node:worker_threads';

const hook = await import(workerData.url);
parentPort.postMessage(await hook.run(workerData.event));
