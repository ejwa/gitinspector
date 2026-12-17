import { PythonShell } from 'python-shell';

const options = {
    // The main python script is in the same directory as this file
    scriptPath: import.meta.dirname,

    // Forward command line arguments, skipping the default node args:
    // arg0 == node executable, arg1 == this file
    args: process.argv.slice(2)
};


// Set encoding used by stdin etc manually. Without this, gitinspector may fail to run.
process.env.PYTHONIOENCODING = 'utf8';

// Start inspector
new PythonShell('gitinspector.py', options)
    .on('message', (message) => {
        console.log(message);
    })
    .end((err, _code, _signal) => {
        if (err) {
            throw err;
        }
    });