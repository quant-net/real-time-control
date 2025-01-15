kill -9 `ps ux | grep 'artiq' | grep -v 'grep' | awk '{print $2}'`
